import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import epochdata as ed  # noqa: E402

RAW = ROOT / "data" / "raw"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_raw_snapshot_matches_manifest():
    manifest = json.loads((RAW / "manifest.json").read_text())
    assert manifest["retrieved_at_utc"]
    assert _sha(RAW / manifest["zip"]["path"]) == manifest["zip"]["sha256"]
    for f in manifest["files"]:
        assert _sha(RAW / "benchmark_data" / f["path"]) == f["sha256"], f["path"]


def _simulate(rng, n, k):
    p = rng.beta(0.6, 0.4, size=n)
    y = rng.random((n, k)) < p[:, None]
    qmeans = y.mean(axis=1)
    return y, qmeans.mean(), qmeans.std(ddof=1) / np.sqrt(n)


@pytest.mark.parametrize("n", [45, 198, 1324])
@pytest.mark.parametrize("k", [1, 2, 4, 8, 16])
def test_infer_runs_is_a_divisor_and_usually_exact(n, k):
    rates = ed.identification_rates(n, k, reps=400, seed=1)
    assert all(r > 0 and k % r == 0 for r in rates)
    assert rates.get(k, 0) > 0.8
    if k > 1:
        assert 1 not in rates


def test_infer_runs_rejects_rounded_entries():
    assert ed.infer_runs(0.898, 0.022, 198) == 0
    assert ed.infer_runs(0.953, 0.032, 45) == 0


@pytest.mark.parametrize("k", [2, 8, 16])
def test_within_question_identity(k):
    """p(1-p) - (n-1) se^2 equals the mean of phat_i (1 - phat_i) exactly."""
    rng = np.random.default_rng(k)
    n = 198
    y, score, se = _simulate(rng, n, k)
    phat = y.mean(axis=1)
    assert np.isclose(score * (1 - score) - (n - 1) * se**2, np.mean(phat * (1 - phat)))


def test_analysis_set_is_complete_and_consistent():
    path = ROOT / "data" / "processed" / "analysis_set.csv"
    if not path.exists():
        pytest.skip("analysis set not built")
    a = pd.read_csv(path)
    assert set(a.benchmark) == {b.key for b in ed.CHOSEN}
    assert a[["score", "stderr"]].notna().all().all()
    assert a.score.between(0, 1).all()
    assert not a.duplicated(["benchmark", "model_version"]).any()
    v = a[a.structure == "verified"]
    assert v.runs.isin(range(1, ed.K_MAX + 1)).all()
    assert a[a.structure != "verified"].runs.isna().all()
    pd.testing.assert_frame_equal(a, ed.build_analysis_set(), check_dtype=False)
