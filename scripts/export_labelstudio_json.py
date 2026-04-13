from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd


INPUT_PATH = Path("exports/annotation_master.csv")
OUTPUT_PATH = Path("exports/annotation_master_labelstudio.json")


def main() -> int:
    try:
        if not INPUT_PATH.exists():
            raise FileNotFoundError(f"Input file not found: {INPUT_PATH}")

        df = pd.read_csv(INPUT_PATH, keep_default_na=False)
        tasks = []
        for _, row in df.iterrows():
            task = {
                "id": row["example_id"],
                "data": {
                    "example_id": row["example_id"],
                    "source_dataset": row["source_dataset"],
                    "query_text": row["query_text"],
                    "context_text": row["context_text"],
                    "clarification_question": row["clarification_question"],
                    "candidate_answers": row["candidate_answers"],
                    "query_len": int(row["query_len"]) if str(row["query_len"]).strip() else "",
                    "complexity_proxy": row["complexity_proxy"],
                    "likely_tasktype_proxy": row["likely_tasktype_proxy"],
                    "tasktype_gold": "",
                    "ask_gold": "",
                    "learning_complexity_gold": "",
                    "bloom_level_gold": "",
                    "support_policy_gold": "",
                    "response_depth_gold": "",
                    "annotator_notes": "",
                },
            }
            tasks.append(task)

        OUTPUT_PATH.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {OUTPUT_PATH}")
        print(f"Tasks exported: {len(tasks)}")
        return 0
    except Exception as exc:
        print(f"Failed to export Label Studio JSON: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
