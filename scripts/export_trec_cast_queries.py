from pathlib import Path
import csv
import sys


def main():
    try:
        import ir_datasets
    except Exception as e:
        print(f"Failed to import ir_datasets: {e}", file=sys.stderr)
        raise

    outdir = Path("data/raw/trec_cast")
    outdir.mkdir(parents=True, exist_ok=True)

    datasets = [
        ("trec-cast/v1/2019", "trec_cast_v1_2019_queries.tsv"),
        ("trec-cast/v1/2020", "trec_cast_v1_2020_queries.tsv"),
    ]

    for ds_name, out_name in datasets:
        ds = ir_datasets.load(ds_name)
        out_path = outdir / out_name
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow([
                "query_id",
                "raw_utterance",
                "topic_number",
                "turn_number",
                "topic_title",
                "topic_description",
            ])
            for q in ds.queries_iter():
                w.writerow([
                    getattr(q, "query_id", ""),
                    getattr(q, "raw_utterance", ""),
                    getattr(q, "topic_number", ""),
                    getattr(q, "turn_number", ""),
                    getattr(q, "topic_title", ""),
                    getattr(q, "topic_description", ""),
                ])
        print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
