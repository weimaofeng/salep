from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


REQUIRED_EXPORTS = [
    Path("exports/annotation_master.csv"),
    Path("exports/annotation_assignment_a.csv"),
    Path("exports/annotation_assignment_b.csv"),
    Path("exports/adjudication_sample.csv"),
]


def build_report() -> str:
    repo_root = Path(".")
    logs_dir = repo_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    missing_files = [path.as_posix() for path in REQUIRED_EXPORTS if not (repo_root / path).exists()]
    findings: list[str] = []
    status = "PASS"

    if missing_files:
        status = "FAIL"
        findings.append(f"- Missing required export files: {', '.join(missing_files)}")
        return "\n".join(
            [
                "# QA Report",
                "",
                f"- Status: {status}",
                *findings,
            ]
        )

    master_path = repo_root / "exports/annotation_master.csv"
    master = pd.read_csv(master_path, keep_default_na=False)

    duplicate_example_ids = int(master["example_id"].duplicated().sum())
    blank_query_count = int(master["query_text"].astype(str).str.strip().eq("").sum())

    if duplicate_example_ids:
        status = "FAIL"
        findings.append(f"- Duplicate example_id values in annotation_master.csv: {duplicate_example_ids}")
    else:
        findings.append("- No duplicate example_id values in annotation_master.csv")

    if blank_query_count:
        status = "FAIL"
        findings.append(f"- Blank query_text values in annotation_master.csv: {blank_query_count}")
    else:
        findings.append("- No blank query_text values in annotation_master.csv")

    overlap = pd.read_csv(repo_root / "exports/adjudication_sample.csv", keep_default_na=False)
    assignment_a = pd.read_csv(repo_root / "exports/annotation_assignment_a.csv", keep_default_na=False)
    assignment_b = pd.read_csv(repo_root / "exports/annotation_assignment_b.csv", keep_default_na=False)
    overlap_count = len(set(assignment_a["example_id"]) & set(assignment_b["example_id"]))

    findings.append(f"- annotation_master.csv rows: {len(master)}")
    findings.append(f"- annotation_assignment_a.csv rows: {len(assignment_a)}")
    findings.append(f"- annotation_assignment_b.csv rows: {len(assignment_b)}")
    findings.append(f"- adjudication_sample.csv rows: {len(overlap)}")
    findings.append(f"- Overlap rows detected between assignments: {overlap_count}")

    report_lines = [
        "# QA Report",
        "",
        f"- Status: {status}",
        *findings,
    ]
    return "\n".join(report_lines)


def main() -> int:
    try:
        report = build_report()
        report_path = Path("logs/qa_report.md")
        report_path.write_text(report + "\n", encoding="utf-8")
        print(report)
        if "- Status: FAIL" in report:
            return 1
        return 0
    except Exception as exc:
        print(f"Failed to run QA checks: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
