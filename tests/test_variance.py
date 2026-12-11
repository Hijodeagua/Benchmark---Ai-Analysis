"""Variance decomposition and minimum detectable gap, checked on simulated question-level data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import variance as v  # noqa: E402


def simulated_rows(run_share: float, runs: int, n: int = 198, models: int = 400, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    p = rng.uniform(0.3, 0.9, models)
    phi = run_share / (1 - run_share)
    p_q = rng.beta((p * phi)[:, None], ((1 - p) * phi)[:, None], size=(models, n))
    q_means = rng.binomial(runs, p_q) / runs
    return pd.DataFrame(
        {
            "benchmark": "sim", "model_version": [f"m{i}" for i in range(models)], "release_date": "2026-01-01", "started_at": "2026-01-01",
            "structure": "verified", "runs": float(runs), "n_questions": n,
            "score": q_means.mean(axis=1), "stderr": q_means.std(axis=1, ddof=1) / np.sqrt(n),
        }
    )


def test_run_share_is_recovered_and_the_lower_bound_sits_below_it():
    for share in (0.2, 0.5):
        c = v.components(simulated_rows(share, runs=8))
        assert abs(c.run_share_est.median() - share) < 0.03
        assert (c.run_share_lower <= c.run_share_est).all()
        # the bound that needs no K is short by exactly (K-1)/K
        assert np.allclose(c.run_share_lower, c.run_share_est * 7 / 8)


def test_question_and_run_parts_add_up_to_the_published_variance():
    c = v.components(simulated_rows(0.4, runs=4))
    rebuilt = c.question_se_est**2 + c.run_sd_est**2 / 4
    assert np.allclose(rebuilt, c.stderr**2)
    assert (c.question_se_est <= c.question_se_upper + 1e-12).all()


def test_single_run_rows_get_no_run_estimate_and_n_effective_questions():
    c = v.components(simulated_rows(0.4, runs=1))
    assert c.run_sd_est.isna().all() and c.run_share_lower.isna().all()
    assert np.allclose(c.n_eff, 198)


def test_gap_matches_the_binomial_formula_and_moves_the_right_way():
    base = v.gap(198, 0.8, run_share=0.4, runs=1, rho=0.0, z=v.Z_P90)
    assert np.isclose(base, v.Z_P90 * np.sqrt(2 * 0.8 * 0.2 / 198))
    assert v.gap(1324, 0.8, 0.4, 1, 0.0, v.Z_P90) < base
    assert v.gap(198, 0.8, 0.4, 8, 0.0, v.Z_P90) < base
    gaps = [v.gap(198, 0.8, 0.4, 1, rho, v.Z_P90) for rho in v.RHOS]
    assert gaps == sorted(gaps, reverse=True)
    # with full correlation only run-to-run noise is left
    assert np.isclose(v.gap(198, 0.8, 0.4, 1, 1.0, v.Z_P90), base * np.sqrt(0.4))
