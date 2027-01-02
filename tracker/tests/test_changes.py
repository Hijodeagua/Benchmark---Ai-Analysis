"""Change detection: the two-day fixture yields exactly the planted changes."""
import json
import tempfile
from pathlib import Path

from pipeline import changes
from pipeline.dry_run import FIX, flatten, simulate


def test_two_day_dry_run_matches_planted():
    with tempfile.TemporaryDirectory() as t:
        _, _, ch = simulate(Path(t))
    want = {k: sorted(v) for k, v in json.loads((FIX / "expected_changes.json").read_text()).items()}
    assert flatten(ch) == want


def test_small_price_move_is_ignored():
    with tempfile.TemporaryDirectory() as t:
        _, _, ch = simulate(Path(t))
    assert not [c for c in ch["price_changes"] if c["model_id"] == "gamma-one"]
    alpha = [c for c in ch["price_changes"] if c["field"] == "blended"][0]
    assert alpha["pct"] == -20.0


def test_no_previous_snapshot_reports_only_failures():
    with tempfile.TemporaryDirectory() as t:
        _, s2, _ = simulate(Path(t))
    ch = changes.compute(s2, None, "x")
    assert ch["previous_date"] is None
    assert ch["counts"]["new_models"] == 0 and ch["counts"]["sources_failed"] == 1
