from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


UNIFIED_COLUMNS = [
    "example_id",
    "source_dataset",
    "source_split",
    "source_record_id",
    "query_text",
    "context_text",
    "clarification_question",
    "candidate_answers",
    "topic_title",
    "topic_description",
    "turn_number",
    "has_clarification_signal",
    "metadata_json",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a unified annotation pool from Qulac, MIMICS-Duo, and TREC CAsT."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root containing data/raw and data/intermediate.",
    )
    return parser.parse_args()


def normalize_for_dedupe(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    return str(value).strip()


def join_nonempty(parts: list[str], sep: str = "\n\n") -> str:
    cleaned = [part for part in (clean_text(p) for p in parts) if part]
    return sep.join(cleaned)


def dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def load_qulac(qulac_path: Path) -> list[dict[str, Any]]:
    if not qulac_path.exists():
        raise FileNotFoundError(f"Qulac file not found: {qulac_path}")

    with qulac_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    if not isinstance(raw, dict) or not raw:
        raise ValueError("Unexpected Qulac format: expected a non-empty dict.")

    index_keys = sorted(next(iter(raw.values())).keys(), key=lambda x: int(x))
    records: list[dict[str, Any]] = []

    for idx in index_keys:
        row = {key: raw.get(key, {}).get(idx) for key in raw.keys()}
        topic = clean_text(row.get("topic"))
        topic_desc = clean_text(row.get("topic_desc"))
        facet_desc = clean_text(row.get("facet_desc"))
        clarification_question = clean_text(row.get("question"))
        answer = clean_text(row.get("answer"))
        candidate_answers = [answer] if answer else []
        metadata = {
            "topic_id": row.get("topic_id"),
            "facet_id": row.get("facet_id"),
            "topic_facet_id": row.get("topic_facet_id"),
            "topic_facet_question_id": row.get("topic_facet_question_id"),
            "topic_type": row.get("topic_type"),
            "facet_type": row.get("facet_type"),
        }
        records.append(
            {
                "source_dataset": "qulac",
                "source_split": "all",
                "source_record_id": clean_text(row.get("topic_facet_question_id")) or f"qulac-{idx}",
                "query_text": topic,
                "context_text": join_nonempty([facet_desc, topic_desc]),
                "clarification_question": clarification_question,
                "candidate_answers": candidate_answers,
                "topic_title": topic,
                "topic_description": topic_desc,
                "turn_number": "",
                "has_clarification_signal": bool(clarification_question),
                "metadata_json": metadata,
            }
        )

    return records


def read_tsv_rows(tsv_path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with tsv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        try:
            header = next(reader)
        except StopIteration:
            return [], []

        sanitized_header = []
        for index, name in enumerate(header):
            name = clean_text(name)
            sanitized_header.append(name or f"_blank_{index}")

        rows: list[dict[str, str]] = []
        for row_idx, row in enumerate(reader, start=1):
            padded = row + [""] * max(0, len(sanitized_header) - len(row))
            rows.append(
                {
                    sanitized_header[col_idx]: clean_text(padded[col_idx])
                    for col_idx in range(len(sanitized_header))
                }
            )
        return sanitized_header, rows


def load_mimics_duo(mimics_root: Path) -> list[dict[str, Any]]:
    if not mimics_root.exists():
        raise FileNotFoundError(f"MIMICS-Duo directory not found: {mimics_root}")

    tsv_paths = sorted(mimics_root.rglob("*.tsv"))
    if not tsv_paths:
        raise FileNotFoundError(f"No TSV files found under {mimics_root}")

    records: list[dict[str, Any]] = []
    for tsv_path in tsv_paths:
        headers, rows = read_tsv_rows(tsv_path)
        option_columns = [col for col in headers if re.fullmatch(r"option_\d+", col)]
        for row_number, row in enumerate(rows, start=1):
            candidate_answers = [row.get(col, "") for col in option_columns if row.get(col, "")]
            metadata = {
                "file_name": tsv_path.name,
                "relative_path": tsv_path.relative_to(mimics_root).as_posix(),
                "raw_fields": {
                    key: value
                    for key, value in row.items()
                    if key not in {"query", "question", *option_columns} and not key.startswith("_blank_")
                },
            }
            records.append(
                {
                    "source_dataset": "mimics-duo",
                    "source_split": tsv_path.stem,
                    "source_record_id": f"{tsv_path.stem}:{row_number}",
                    "query_text": row.get("query", ""),
                    "context_text": "",
                    "clarification_question": row.get("question", ""),
                    "candidate_answers": candidate_answers,
                    "topic_title": "",
                    "topic_description": "",
                    "turn_number": "",
                    "has_clarification_signal": True,
                    "metadata_json": metadata,
                }
            )
    return records


def load_trec_cast(trec_root: Path) -> list[dict[str, Any]]:
    if not trec_root.exists():
        raise FileNotFoundError(f"TREC CAsT directory not found: {trec_root}")

    tsv_paths = sorted(trec_root.glob("*.tsv"))
    if not tsv_paths:
        raise FileNotFoundError(f"No TSV files found under {trec_root}")

    records: list[dict[str, Any]] = []
    for tsv_path in tsv_paths:
        _, rows = read_tsv_rows(tsv_path)
        split_name = tsv_path.stem.replace("trec_cast_", "")
        for row_number, row in enumerate(rows, start=1):
            topic_title = row.get("topic_title", "")
            topic_description = row.get("topic_description", "")
            metadata = {
                "file_name": tsv_path.name,
                "query_id": row.get("query_id", ""),
                "topic_number": row.get("topic_number", ""),
            }
            records.append(
                {
                    "source_dataset": "trec-cast",
                    "source_split": split_name,
                    "source_record_id": row.get("query_id", "") or f"{split_name}:{row_number}",
                    "query_text": row.get("raw_utterance", ""),
                    "context_text": join_nonempty([topic_title, topic_description]),
                    "clarification_question": "",
                    "candidate_answers": [],
                    "topic_title": topic_title,
                    "topic_description": topic_description,
                    "turn_number": row.get("turn_number", ""),
                    "has_clarification_signal": False,
                    "metadata_json": metadata,
                }
            )
    return records


def deduplicate_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for record in records:
        key = (
            record["source_dataset"],
            normalize_for_dedupe(record["query_text"]),
            normalize_for_dedupe(record["clarification_question"]),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(record)
    return deduped


def finalize_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    finalized: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        finalized.append(
            {
                "example_id": f"{record['source_dataset']}-{index:06d}",
                "source_dataset": record["source_dataset"],
                "source_split": record["source_split"],
                "source_record_id": record["source_record_id"],
                "query_text": clean_text(record["query_text"]),
                "context_text": clean_text(record["context_text"]),
                "clarification_question": clean_text(record["clarification_question"]),
                "candidate_answers": dump_json(record["candidate_answers"]),
                "topic_title": clean_text(record["topic_title"]),
                "topic_description": clean_text(record["topic_description"]),
                "turn_number": clean_text(record["turn_number"]),
                "has_clarification_signal": bool(record["has_clarification_signal"]),
                "metadata_json": dump_json(record["metadata_json"]),
            }
        )
    return finalized


def write_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        for record in records:
            json_record = dict(record)
            json_record["candidate_answers"] = json.loads(record["candidate_answers"])
            json_record["metadata_json"] = json.loads(record["metadata_json"])
            f.write(json.dumps(json_record, ensure_ascii=False) + "\n")


def write_csv(records: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=UNIFIED_COLUMNS)
        writer.writeheader()
        writer.writerows(records)


def print_counts(records: list[dict[str, Any]]) -> None:
    counts = Counter(record["source_dataset"] for record in records)
    for dataset_name in sorted(counts):
        print(f"{dataset_name}: {counts[dataset_name]} rows")
    print(f"total: {len(records)} rows")


def main() -> int:
    args = parse_args()
    repo_root = args.repo_root.resolve()

    try:
        qulac_path = repo_root / "data/raw/qulac/data/qulac/qulac.json"
        mimics_root = repo_root / "data/raw/MIMICS-Duo"
        trec_root = repo_root / "data/raw/trec_cast"
        outdir = repo_root / "data/intermediate"
        outdir.mkdir(parents=True, exist_ok=True)

        raw_records = []
        raw_records.extend(load_qulac(qulac_path))
        raw_records.extend(load_mimics_duo(mimics_root))
        raw_records.extend(load_trec_cast(trec_root))

        deduped = deduplicate_records(raw_records)
        finalized = finalize_records(deduped)

        jsonl_path = outdir / "unified_pool.jsonl"
        csv_path = outdir / "unified_pool.csv"
        write_jsonl(finalized, jsonl_path)
        write_csv(finalized, csv_path)
        print_counts(finalized)
        print(f"Wrote {jsonl_path}")
        print(f"Wrote {csv_path}")
        return 0
    except Exception as exc:
        print(f"Failed to build unified pool: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
