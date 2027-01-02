"""Two-day dry run on fixtures (verification check 3).

Builds day 1 and day 2 snapshots from tests/fixtures/day{1,2}.json in a
temporary registry, computes changes.json for day 2, and checks it lists
exactly the planted differences in tests/fixtures/expected_changes.json.
Writes the result to reports/dry_run/.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from jsonschema import validate

from pipeline import build, changes
from pipeline.config import REPORTS, ROOT, SCHEMAS
from pipeline.registry import Registry

FIX = ROOT / "tests" / "fixtures"


def status(p, state="ok", msg=""):
    return {"status": state, "message": msg, "retrieved_at": p["retrieved_at"], "sha256": p["sha256"],
            "data_as_of": p.get("data_as_of"), "last_success": p["retrieved_at"][:10], "notes": []}


def simulate(tmp: Path) -> tuple[dict, dict, dict]:
    d1 = json.loads((FIX / "day1.json").read_text())
    d2 = json.loads((FIX / "day2.json").read_text())
    reg = Registry(tmp)
    s1 = build.build_snapshot(d1, {k: status(v) for k, v in d1.items()}, "2026-01-01",
                              "2026-01-01T06:00:00Z", reg=reg, write_reports=False)
    # day 2: openrouter fails, so yesterday's payload is reused, as gather() does.
    st2 = {k: status(v) for k, v in d2.items()}
    d2["openrouter"] = d1["openrouter"]
    st2["openrouter"] = status(d1["openrouter"], "failed", "HTTP 503 (showing cached data from 2026-01-01)")
    s2 = build.build_snapshot(d2, st2, "2026-01-02", "2026-01-02T06:00:00Z", reg=reg, write_reports=False)
    ch = changes.compute(s2, s1, "2026-01-02T06:00:00Z")
    return s1, s2, ch


def flatten(ch: dict) -> dict:
    return {
        "new_models": sorted(m["model_id"] for m in ch["new_models"]),
        "tier_changes": sorted([c["domain"], c["model_id"], c["from"], c["to"]] for c in ch["tier_changes"]),
        "price_changes": sorted([c["model_id"], c["source"], c["field"]] for c in ch["price_changes"]),
        "new_leaders": sorted([c["domain"], c["feed"], c["previous"]["model_id"], c["current"]["model_id"]]
                              for c in ch["new_leaders"]),
        "sources_failed": sorted(s["source"] for s in ch["sources_failed"]),
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        s1, s2, ch = simulate(Path(t))
    for s in (s1, s2):
        validate(s, json.loads((SCHEMAS / "latest.schema.json").read_text()))
    validate(ch, json.loads((SCHEMAS / "changes.schema.json").read_text()))
    got = flatten(ch)
    want = json.loads((FIX / "expected_changes.json").read_text())
    want = {k: sorted(v) for k, v in want.items()}
    out = REPORTS / "dry_run"
    out.mkdir(parents=True, exist_ok=True)
    (out / "changes_day2.json").write_text(json.dumps(ch, indent=1) + "\n")
    ok = got == want
    (out / "result.md").write_text(
        "# Two-day dry run\n\n"
        f"Result: {'PASS' if ok else 'FAIL'}. changes.json for day 2 lists "
        f"{'exactly' if ok else 'NOT exactly'} the planted differences.\n\n"
        f"Expected:\n\n```json\n{json.dumps(want, indent=1)}\n```\n\nGot:\n\n```json\n{json.dumps(got, indent=1)}\n```\n")
    print("dry run", "PASS" if ok else "FAIL")
    if not ok:
        print(json.dumps({"want": want, "got": got}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
