# README_ANNOTATION

## Purpose

This workspace builds a unified annotation pool from Qulac, MIMICS-Duo, and TREC CAsT, then prepares manual annotation files for query-implied support policy annotation in a Search-as-Learning study.

Final gold labels must be manually reviewed before they are treated as research-ready.

## Exact Run Order

1. `py -3.11 -m venv .venv`
2. `.\.venv\Scripts\Activate.ps1`
3. `python -m pip install --upgrade pip wheel setuptools`
4. `pip install pandas pyarrow jsonlines ir_datasets pyyaml openpyxl tqdm scikit-learn`
5. `python scripts/export_trec_cast_queries.py`
6. `python scripts/build_unified_pool.py`
7. `python scripts/sample_for_annotation.py --input data/intermediate/unified_pool.csv --target-size 800 --seed 42`
8. `python scripts/qa_checks.py`
9. `python scripts/export_labelstudio_json.py`
10. `python scripts/export_excel.py`
11. `python scripts/compute_agreement.py exports/annotation_assignment_a.csv exports/annotation_assignment_b.csv`
12. `python scripts/build_adjudication_pack.py`

## Expected Inputs

- `data/raw/qulac/data/qulac/qulac.json`
- `data/raw/MIMICS-Duo/**/*.tsv`
- `ir_datasets` access for:
  - `trec-cast/v1/2019`
  - `trec-cast/v1/2020`
- `data/intermediate/unified_pool.csv` as the input to the sampling stage
- Completed overlapping annotator CSVs as the practical input to agreement analysis after human labeling

## Expected Outputs

- `data/raw/trec_cast/trec_cast_v1_2019_queries.tsv`
- `data/raw/trec_cast/trec_cast_v1_2020_queries.tsv`
- `data/intermediate/unified_pool.jsonl`
- `data/intermediate/unified_pool.csv`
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

## Annotation Fields

- `tasktype_gold`: Main query intent type. Use `fact-seeking`, `transactional`, or `learning-oriented`.
- `ask_gold`: Whether a clarification question is warranted before a strong answer. Use `true` or `false`.
- `learning_complexity_gold`: Query-implied explanation burden. Use `low`, `medium`, or `high`.
- `bloom_level_gold`: Query-implied cognitive demand. Use `remember`, `understand`, `apply`, `analyze`, `evaluate`, or `create`.
- `support_policy_gold`: Best first-response policy implied by the query. Use `direct_answer`, `clarify_first`, `scaffolded_explanation`, `compare_and_explain`, `procedural_guidance`, or `decision_support`.
- `response_depth_gold`: Depth needed for a strong first response. Use `low`, `medium`, or `high`.
- `annotator_notes`: Free-text notes for edge cases, uncertainty, or adjudication context.

## Notes

- `bloom_level_gold` reflects the cognitive demand implied by the query, not the user's true mental state.
- `support_policy_gold` reflects the response policy implied by the query, not assistant persona truth.
- Agreement reports are only meaningful after the overlapping rows are manually labeled by two annotators.
