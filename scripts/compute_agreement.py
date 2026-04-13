from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score


LABEL_FIELDS = [
    "tasktype_gold",
    "ask_gold",
    "learning_complexity_gold",
    "bloom_level_gold",
    "support_policy_gold",
    "response_depth_gold",
]

ORDINAL_FIELDS = {
    "learning_complexity_gold": ["low", "medium", "high"],
    "bloom_level_gold": ["remember", "understand", "apply", "analyze", "evaluate", "create"],
    "response_depth_gold": ["low", "medium", "high"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute inter-annotator agreement on overlapping rows.")
    parser.add_argument("annotator_a_csv", type=Path, help="First annotator CSV file.")
    parser.add_argument("annotator_b_csv", type=Path, help="Second annotator CSV file.")
    parser.add_argument("--output-dir", type=Path, default=Path("exports"), help="Directory for agreement outputs.")
    return parser.parse_args()


def normalize_label(value: object) -> str:
    return str(value).strip()


def compute_field_metrics(field: str, merged: pd.DataFrame) -> dict[str, object]:
    col_a = f"{field}_a"
    col_b = f"{field}_b"
    comparable = merged[
        merged[col_a].map(normalize_label).ne("") & merged[col_b].map(normalize_label).ne("")
    ].copy()

    comparable_n = len(comparable)
    if comparable_n == 0:
        return {
            "field": field,
            "overlap_rows": len(merged),
            "comparable_rows": 0,
            "raw_agreement": "",
            "kappa_type": "quadratic_weighted" if field in ORDINAL_FIELDS else "cohen",
            "kappa": "",
        }

    comparable[col_a] = comparable[col_a].map(normalize_label)
    comparable[col_b] = comparable[col_b].map(normalize_label)
    raw_agreement = (comparable[col_a] == comparable[col_b]).mean()

    if field in ORDINAL_FIELDS:
        categories = ORDINAL_FIELDS[field]
        valid = comparable[col_a].isin(categories) & comparable[col_b].isin(categories)
        if valid.any():
            kappa = cohen_kappa_score(
                comparable.loc[valid, col_a],
                comparable.loc[valid, col_b],
                labels=categories,
                weights="quadratic",
            )
        else:
            kappa = ""
        kappa_type = "quadratic_weighted"
    else:
        labels = sorted(set(comparable[col_a]) | set(comparable[col_b]))
        kappa = cohen_kappa_score(comparable[col_a], comparable[col_b], labels=labels) if labels else ""
        kappa_type = "cohen"

    return {
        "field": field,
        "overlap_rows": len(merged),
        "comparable_rows": comparable_n,
        "raw_agreement": round(float(raw_agreement), 4),
        "kappa_type": kappa_type,
        "kappa": "" if kappa == "" else round(float(kappa), 4),
    }


def build_markdown(summary_df: pd.DataFrame, annotator_a_csv: Path, annotator_b_csv: Path, overlap_rows: int) -> str:
    lines = [
        "# Agreement Report",
        "",
        f"- Annotator A file: {annotator_a_csv.as_posix()}",
        f"- Annotator B file: {annotator_b_csv.as_posix()}",
        f"- Overlapping rows: {overlap_rows}",
        "",
        "| field | comparable_rows | raw_agreement | kappa_type | kappa |",
        "| --- | ---: | ---: | --- | ---: |",
    ]

    for _, row in summary_df.iterrows():
        raw_agreement = row["raw_agreement"] if row["raw_agreement"] != "" else "NA"
        kappa = row["kappa"] if row["kappa"] != "" else "NA"
        lines.append(
            f"| {row['field']} | {row['comparable_rows']} | {raw_agreement} | {row['kappa_type']} | {kappa} |"
        )

    return "\n".join(lines)


def main() -> int:
    args = parse_args()

    try:
        if not args.annotator_a_csv.exists():
            raise FileNotFoundError(f"Annotator A CSV not found: {args.annotator_a_csv}")
        if not args.annotator_b_csv.exists():
            raise FileNotFoundError(f"Annotator B CSV not found: {args.annotator_b_csv}")

        df_a = pd.read_csv(args.annotator_a_csv, keep_default_na=False)
        df_b = pd.read_csv(args.annotator_b_csv, keep_default_na=False)

        required = {"example_id", *LABEL_FIELDS}
        missing_a = sorted(required - set(df_a.columns))
        missing_b = sorted(required - set(df_b.columns))
        if missing_a:
            raise ValueError(f"Annotator A CSV is missing columns: {missing_a}")
        if missing_b:
            raise ValueError(f"Annotator B CSV is missing columns: {missing_b}")

        df_a = df_a[["example_id", *LABEL_FIELDS]].copy()
        df_b = df_b[["example_id", *LABEL_FIELDS]].copy()
        df_a = df_a.rename(columns={field: f"{field}_a" for field in LABEL_FIELDS})
        df_b = df_b.rename(columns={field: f"{field}_b" for field in LABEL_FIELDS})

        merged = df_a.merge(df_b, on="example_id", how="inner")
        if merged.empty:
            raise ValueError("No overlapping example_id rows were found between the two files.")

        rows = [compute_field_metrics(field, merged) for field in LABEL_FIELDS]
        summary_df = pd.DataFrame(rows)
        args.output_dir.mkdir(parents=True, exist_ok=True)

        summary_path = args.output_dir / "agreement_summary.csv"
        report_path = args.output_dir / "agreement_report.md"
        summary_df.to_csv(summary_path, index=False)
        report = build_markdown(summary_df, args.annotator_a_csv, args.annotator_b_csv, len(merged))
        report_path.write_text(report + "\n", encoding="utf-8")

        print(report)
        print(f"Wrote {summary_path}")
        print(f"Wrote {report_path}")
        return 0
    except Exception as exc:
        print(f"Failed to compute agreement: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
