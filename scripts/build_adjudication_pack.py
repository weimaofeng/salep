from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


BASE_COLUMNS = [
    "example_id",
    "source_dataset",
    "query_text",
    "context_text",
    "clarification_question",
    "candidate_answers",
    "query_len",
    "complexity_proxy",
    "likely_tasktype_proxy",
]

LABEL_COLUMNS = [
    "tasktype_gold",
    "ask_gold",
    "learning_complexity_gold",
    "bloom_level_gold",
    "support_policy_gold",
    "response_depth_gold",
    "annotator_notes",
]


def main() -> int:
    try:
        assignment_a_path = Path("exports/annotation_assignment_a.csv")
        assignment_b_path = Path("exports/annotation_assignment_b.csv")
        output_path = Path("exports/adjudication_pack.csv")

        if not assignment_a_path.exists():
            raise FileNotFoundError(f"Assignment A file not found: {assignment_a_path}")
        if not assignment_b_path.exists():
            raise FileNotFoundError(f"Assignment B file not found: {assignment_b_path}")

        df_a = pd.read_csv(assignment_a_path, keep_default_na=False)
        df_b = pd.read_csv(assignment_b_path, keep_default_na=False)

        required = set(BASE_COLUMNS + LABEL_COLUMNS)
        missing_a = sorted(required - set(df_a.columns))
        missing_b = sorted(required - set(df_b.columns))
        if missing_a:
            raise ValueError(f"Assignment A is missing columns: {missing_a}")
        if missing_b:
            raise ValueError(f"Assignment B is missing columns: {missing_b}")

        df_a = df_a[BASE_COLUMNS + LABEL_COLUMNS].copy()
        df_b = df_b[BASE_COLUMNS + LABEL_COLUMNS].copy()

        df_a = df_a.rename(columns={column: f"{column}_a" for column in LABEL_COLUMNS})
        df_b = df_b.rename(columns={column: f"{column}_b" for column in LABEL_COLUMNS})

        merged = df_a.merge(
            df_b[["example_id", *[f"{column}_b" for column in LABEL_COLUMNS]]],
            on="example_id",
            how="inner",
        )
        if merged.empty:
            raise ValueError("No overlapping rows were found between assignment files.")

        merged["tasktype_final"] = ""
        merged["ask_final"] = ""
        merged["learning_complexity_final"] = ""
        merged["bloom_level_final"] = ""
        merged["support_policy_final"] = ""
        merged["response_depth_final"] = ""
        merged["adjudicator_notes"] = ""

        output_columns = [
            *BASE_COLUMNS,
            "tasktype_gold_a",
            "tasktype_gold_b",
            "ask_gold_a",
            "ask_gold_b",
            "learning_complexity_gold_a",
            "learning_complexity_gold_b",
            "bloom_level_gold_a",
            "bloom_level_gold_b",
            "support_policy_gold_a",
            "support_policy_gold_b",
            "response_depth_gold_a",
            "response_depth_gold_b",
            "annotator_notes_a",
            "annotator_notes_b",
            "tasktype_final",
            "ask_final",
            "learning_complexity_final",
            "bloom_level_final",
            "support_policy_final",
            "response_depth_final",
            "adjudicator_notes",
        ]

        merged = merged[output_columns].copy()
        merged.to_csv(output_path, index=False)
        print(f"Wrote {output_path}")
        print(f"Rows exported: {len(merged)}")
        return 0
    except Exception as exc:
        print(f"Failed to build adjudication pack: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
