from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "example_id",
    "source_dataset",
    "query_text",
    "context_text",
    "clarification_question",
    "candidate_answers",
    "query_len",
    "complexity_proxy",
    "likely_tasktype_proxy",
    "tasktype_gold",
    "ask_gold",
    "learning_complexity_gold",
    "bloom_level_gold",
    "support_policy_gold",
    "response_depth_gold",
    "annotator_notes",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create stratified annotation samples from the unified pool."
    )
    parser.add_argument("--input", type=Path, required=True, help="Path to unified_pool.csv")
    parser.add_argument("--target-size", type=int, default=800, help="Unique master sample size.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("exports"), help="Directory for annotation exports."
    )
    parser.add_argument("--assignment-size", type=int, default=400, help="Rows in each assignment file.")
    parser.add_argument("--overlap-size", type=int, default=80, help="Rows shared by both assignments.")
    return parser.parse_args()


def tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", (text or "").lower())


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def compute_query_len(text: str) -> int:
    return len(tokenize(text))


def compute_complexity_proxy(text: str) -> str:
    lowered = (text or "").lower()
    tokens = tokenize(lowered)
    token_count = len(tokens)
    punctuation_hits = sum(ch in lowered for ch in [",", ";", ":", "(", ")", "/", "?"])
    conjunction_hits = sum(word in tokens for word in ["and", "or", "but", "because", "while", "versus", "vs"])
    multipart_hits = sum(
        phrase in lowered
        for phrase in [
            "difference between",
            "compare",
            "pros and cons",
            "step by step",
            "how to",
            "best way",
            "what are the",
        ]
    )

    score = 0
    if token_count >= 7:
        score += 1
    if token_count >= 13:
        score += 1
    score += punctuation_hits
    score += conjunction_hits
    score += multipart_hits

    if score >= 4:
        return "high"
    if score >= 2:
        return "medium"
    return "low"


def compute_likely_tasktype_proxy(text: str, clarification_question: str) -> str:
    lowered = f"{text} {clarification_question}".lower()
    tokens = set(tokenize(lowered))

    transactional_terms = {
        "buy",
        "book",
        "download",
        "install",
        "apply",
        "register",
        "renew",
        "cancel",
        "refund",
        "pay",
        "schedule",
        "reserve",
        "track",
        "login",
        "sign",
        "order",
        "fix",
        "troubleshoot",
    }
    learning_terms = {
        "how",
        "why",
        "learn",
        "explain",
        "tutorial",
        "guide",
        "compare",
        "difference",
        "overview",
        "example",
        "examples",
        "understand",
    }
    fact_terms = {
        "who",
        "what",
        "when",
        "where",
        "which",
        "definition",
        "meaning",
        "population",
        "capital",
        "date",
        "age",
        "symptoms",
    }

    if tokens & transactional_terms:
        return "transactional"
    if tokens & learning_terms or "how to" in lowered:
        return "learning"
    if tokens & fact_terms:
        return "fact"
    if lowered.endswith("?") and any(lowered.startswith(prefix) for prefix in ("what", "who", "when", "where", "which")):
        return "fact"
    return "learning" if len(tokens) >= 8 else "fact"


def allocate_counts(group_sizes: dict[str, int], target_n: int) -> dict[str, int]:
    total_available = sum(group_sizes.values())
    if target_n > total_available:
        raise ValueError(f"Requested sample size {target_n} exceeds available rows {total_available}.")

    if target_n == total_available:
        return dict(group_sizes)

    exact = {key: (size / total_available) * target_n for key, size in group_sizes.items()}
    allocated = {key: min(group_sizes[key], int(value)) for key, value in exact.items()}
    remaining = target_n - sum(allocated.values())

    while remaining > 0:
        candidates = sorted(
            group_sizes.keys(),
            key=lambda key: (exact[key] - allocated[key], group_sizes[key] - allocated[key], key),
            reverse=True,
        )
        advanced = False
        for key in candidates:
            if allocated[key] < group_sizes[key]:
                allocated[key] += 1
                remaining -= 1
                advanced = True
                if remaining == 0:
                    break
        if not advanced:
            break

    if sum(allocated.values()) != target_n:
        raise ValueError("Failed to allocate the requested sample size across strata.")
    return allocated


def stratified_sample(df: pd.DataFrame, target_n: int, seed: int) -> pd.DataFrame:
    if target_n <= 0:
        return df.iloc[0:0].copy()

    stratum_sizes = df["stratum"].value_counts().sort_index().to_dict()
    allocations = allocate_counts(stratum_sizes, target_n)
    rng = random.Random(seed)
    chosen_indices: list[int] = []

    for stratum in sorted(allocations):
        n_rows = allocations[stratum]
        group_indices = df.index[df["stratum"] == stratum].tolist()
        rng.shuffle(group_indices)
        chosen_indices.extend(group_indices[:n_rows])

    sampled = df.loc[chosen_indices].copy()
    sampled = sampled.sample(frac=1, random_state=seed).reset_index(drop=True)
    return sampled


def annotate_helpers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["query_text"] = df["query_text"].fillna("").map(normalize_whitespace)
    df["context_text"] = df["context_text"].fillna("").map(normalize_whitespace)
    df["clarification_question"] = df["clarification_question"].fillna("").map(normalize_whitespace)
    df["candidate_answers"] = df["candidate_answers"].fillna("[]").map(lambda value: value if str(value).strip() else "[]")
    df["query_len"] = df["query_text"].map(compute_query_len)
    df["complexity_proxy"] = df["query_text"].map(compute_complexity_proxy)
    df["likely_tasktype_proxy"] = df.apply(
        lambda row: compute_likely_tasktype_proxy(row["query_text"], row["clarification_question"]),
        axis=1,
    )
    for column in [
        "tasktype_gold",
        "ask_gold",
        "learning_complexity_gold",
        "bloom_level_gold",
        "support_policy_gold",
        "response_depth_gold",
        "annotator_notes",
    ]:
        df[column] = ""
    return df


def build_outputs(master: pd.DataFrame, assignment_a: pd.DataFrame, assignment_b: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    master.to_csv(output_dir / "annotation_master.csv", index=False)
    assignment_a.to_csv(output_dir / "annotation_assignment_a.csv", index=False)
    assignment_b.to_csv(output_dir / "annotation_assignment_b.csv", index=False)
    overlap = assignment_a[assignment_a["example_id"].isin(set(assignment_b["example_id"]))].copy()
    overlap.to_csv(output_dir / "adjudication_sample.csv", index=False)


def validate_assignment_sizes(
    master: pd.DataFrame,
    assignment_a: pd.DataFrame,
    assignment_b: pd.DataFrame,
    assignment_size: int,
    overlap_size: int,
) -> None:
    overlap_ids = set(assignment_a["example_id"]) & set(assignment_b["example_id"])
    if len(master) != len(master["example_id"].unique()):
        raise ValueError("annotation_master contains duplicate example_id values.")
    if len(assignment_a) != assignment_size or len(assignment_b) != assignment_size:
        raise ValueError(f"Assignments do not contain the required {assignment_size} rows each.")
    if len(overlap_ids) != overlap_size:
        raise ValueError(f"Expected {overlap_size} overlapping rows, found {len(overlap_ids)}.")


def main() -> int:
    args = parse_args()

    try:
        if not args.input.exists():
            raise FileNotFoundError(f"Input file not found: {args.input}")
        if args.overlap_size >= args.assignment_size:
            raise ValueError("overlap-size must be smaller than assignment-size.")

        df = pd.read_csv(args.input)
        required_input = {
            "example_id",
            "source_dataset",
            "query_text",
            "context_text",
            "clarification_question",
            "candidate_answers",
            "has_clarification_signal",
        }
        missing = sorted(required_input - set(df.columns))
        if missing:
            raise ValueError(f"Input file is missing required columns: {missing}")

        df["has_clarification_signal"] = df["has_clarification_signal"].map(
            lambda value: str(value).strip().lower() in {"true", "1", "yes"}
        )
        df["stratum"] = df.apply(
            lambda row: f"{row['source_dataset']}|{str(row['has_clarification_signal']).lower()}",
            axis=1,
        )

        master_n = min(args.target_size, len(df))
        if master_n < (2 * args.assignment_size - args.overlap_size):
            raise ValueError(
                "Not enough unique rows to satisfy the requested assignment sizes and overlap."
            )

        master = stratified_sample(df, master_n, args.seed)
        overlap = stratified_sample(master, args.overlap_size, args.seed + 1)
        overlap_ids = set(overlap["example_id"])
        non_overlap_pool = master[~master["example_id"].isin(overlap_ids)].copy()

        non_overlap_needed = (args.assignment_size - args.overlap_size) * 2
        assigned_non_overlap = stratified_sample(non_overlap_pool, non_overlap_needed, args.seed + 2)

        a_only_n = args.assignment_size - args.overlap_size
        a_only = stratified_sample(assigned_non_overlap, a_only_n, args.seed + 3)
        a_only_ids = set(a_only["example_id"])
        b_only = assigned_non_overlap[~assigned_non_overlap["example_id"].isin(a_only_ids)].copy()
        b_only = b_only.sample(frac=1, random_state=args.seed + 4).reset_index(drop=True)

        assignment_a = pd.concat([overlap, a_only], ignore_index=True)
        assignment_b = pd.concat([overlap, b_only], ignore_index=True)

        master = annotate_helpers(master)[REQUIRED_COLUMNS]
        assignment_a = annotate_helpers(assignment_a)[REQUIRED_COLUMNS]
        assignment_b = annotate_helpers(assignment_b)[REQUIRED_COLUMNS]

        master = master.sample(frac=1, random_state=args.seed + 5).reset_index(drop=True)
        assignment_a = assignment_a.sample(frac=1, random_state=args.seed + 6).reset_index(drop=True)
        assignment_b = assignment_b.sample(frac=1, random_state=args.seed + 7).reset_index(drop=True)

        validate_assignment_sizes(master, assignment_a, assignment_b, args.assignment_size, args.overlap_size)
        build_outputs(master, assignment_a, assignment_b, args.output_dir)

        unassigned_count = len(master) - len(set(assignment_a["example_id"]) | set(assignment_b["example_id"]))
        print(f"annotation_master: {len(master)} rows")
        print(f"annotation_assignment_a: {len(assignment_a)} rows")
        print(f"annotation_assignment_b: {len(assignment_b)} rows")
        print(f"adjudication_sample: {args.overlap_size} rows")
        print(f"unassigned_master_rows: {unassigned_count}")
        return 0
    except Exception as exc:
        print(f"Failed to create annotation samples: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
