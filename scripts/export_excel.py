from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


CSV_FILES = [
    Path("exports/annotation_master.csv"),
    Path("exports/annotation_assignment_a.csv"),
    Path("exports/annotation_assignment_b.csv"),
    Path("exports/adjudication_sample.csv"),
]


def main() -> int:
    try:
        for csv_path in CSV_FILES:
            if not csv_path.exists():
                raise FileNotFoundError(f"Input CSV not found: {csv_path}")

        for csv_path in CSV_FILES:
            df = pd.read_csv(csv_path, keep_default_na=False)
            xlsx_path = csv_path.with_suffix(".xlsx")
            df.to_excel(xlsx_path, index=False)
            print(f"Wrote {xlsx_path}")

        return 0
    except Exception as exc:
        print(f"Failed to export Excel workbooks: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
