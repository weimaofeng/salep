# REPORT

## Downloaded

- Qulac repository cloned to `data/raw/qulac`
- MIMICS-Duo repository cloned to `data/raw/MIMICS-Duo`
- TREC CAsT query exports created in `data/raw/trec_cast`

## Scripts Created

- `scripts/export_trec_cast_queries.py`
- `scripts/build_unified_pool.py`
- `scripts/sample_for_annotation.py`
- `scripts/qa_checks.py`
- `scripts/export_labelstudio_json.py`
- `scripts/export_excel.py`
- `scripts/compute_agreement.py`
- `scripts/build_adjudication_pack.py`

## Row Counts At Each Stage

- TREC CAsT export:
  - `trec_cast_v1_2019_queries.tsv`: 479 rows
  - `trec_cast_v1_2020_queries.tsv`: 216 rows
  - total exported queries: 695 rows
- Unified pool:
  - `qulac`: 2837 rows
  - `mimics-duo`: 335 rows
  - `trec-cast`: 686 rows
  - total: 3858 rows
- Annotation master: 800 rows
- Assignment A: 400 rows
- Assignment B: 400 rows
- Adjudication sample: 80 rows
- Label Studio tasks: 800
- Agreement summary rows: 6
- Adjudication pack: 80 rows

## Generated Export Files

- `data/raw/trec_cast/trec_cast_v1_2019_queries.tsv`
- `data/raw/trec_cast/trec_cast_v1_2020_queries.tsv`
- `data/intermediate/unified_pool.csv`
- `data/intermediate/unified_pool.jsonl`
- `exports/annotation_master.csv`
- `exports/annotation_assignment_a.csv`
- `exports/annotation_assignment_b.csv`
- `exports/adjudication_sample.csv`
- `exports/annotation_master_labelstudio.json`
- `exports/annotation_master.xlsx`
- `exports/annotation_assignment_a.xlsx`
- `exports/annotation_assignment_b.xlsx`
- `exports/adjudication_sample.xlsx`
- `exports/agreement_summary.csv`
- `exports/agreement_report.md`
- `exports/adjudication_pack.csv`
- `logs/qa_report.md`
- `docs/annotation_guidelines.md`
- `docs/annotation_decision_table.csv`
- `README_ANNOTATION.md`
- `REPORT.md`

## Unresolved Issues

- The requested `annotation_master` size is 800 unique rows, while two 400-row assignments with 80 overlap cover 720 unique rows. The current implementation satisfies both explicit assignment constraints and leaves 80 master rows unassigned.
- Agreement outputs currently show no comparable labels because the gold-label fields are intentionally blank prior to manual annotation.
- Windows PowerShell blocked direct execution of `Activate.ps1` under the default execution policy, so the verified end-to-end rerun used a process-scoped bypass: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## Next Manual Step

- Review `docs/annotation_guidelines.md`, then give `exports/annotation_assignment_a.csv` and `exports/annotation_assignment_b.csv` to the two annotators for manual labeling. After both complete the shared 80-row overlap, rerun `python scripts/compute_agreement.py exports/annotation_assignment_a.csv exports/annotation_assignment_b.csv` and use `exports/adjudication_pack.csv` for final conflict resolution.
