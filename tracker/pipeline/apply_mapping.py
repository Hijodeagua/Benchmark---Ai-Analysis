"""Apply reviewed rows from reports/mapping_candidates.csv to the registry.

Set `accept` to `y` (use suggested_model_id), `n` (record as rejected), or a
model_id (map to that id instead). Blank rows are left alone.
"""
import csv
import sys

from pipeline.config import REPORTS
from pipeline.registry import Registry


def main() -> int:
    reg = Registry()
    n = 0
    with (REPORTS / "mapping_candidates.csv").open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            a = (r.get("accept") or "").strip()
            if not a:
                continue
            if a.lower() == "n":
                mid, status = r["suggested_model_id"], "rejected"
            else:
                mid, status = (r["suggested_model_id"] if a.lower() == "y" else a), "reviewed"
            if status == "reviewed" and mid not in reg.models:
                print(f"skip {r['source_name']}: unknown model_id {mid}", file=sys.stderr)
                continue
            reg.mapping[(r["source"], r["source_name"])] = {"source": r["source"], "source_name": r["source_name"],
                                                            "model_id": mid, "status": status, "note": "from mapping_candidates.csv"}
            n += 1
    reg.save()
    print(f"applied {n} rows; rerun `make offline` to rebuild outputs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
