"""Verification check 4.

The brief asked that shrunken estimates sit between the raw score and the benchmark
mean. The model now pools toward a release-date trend plus a family effect, so the
reference point is each row's pooling target instead of one benchmark mean.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

POSTERIOR = ROOT / "reports" / "tables" / "posterior_summary.csv"
TOL = 0.002  # 0.2 points: Monte Carlo error plus the logit-to-probability curvature
ESS_FLOOR = 1000


@pytest.fixture(scope="module")
def post():
    if not POSTERIOR.exists():
        pytest.skip("model not fitted")
    return pd.read_csv(POSTERIOR)


def test_estimates_sit_between_raw_score_and_pooling_target(post):
    lo = np.minimum(post.raw, post.target) - TOL
    hi = np.maximum(post.raw, post.target) + TOL
    outside = post[(post.post_mean < lo) | (post.post_mean > hi)]
    assert outside.empty, outside[["benchmark", "model_version", "raw", "post_mean", "target"]].to_string()


def test_no_estimate_moves_away_from_its_target(post):
    """Rows with thousands of effective questions barely move at all, so the direction of
    their move is below what the sampler can resolve. The allowance is 4 Monte Carlo
    standard errors of the posterior mean, with ESS_FLOOR below the smallest bulk ESS
    of the main fits."""
    gap = post.target - post.raw
    toward = (post.post_mean - post.raw) * np.sign(gap)
    mc_error = 4 * post.post_sd / np.sqrt(ESS_FLOOR)
    clear = gap.abs() > 0.01
    away = post[clear & (toward < -mc_error)]
    assert away.empty, away[["benchmark", "model_version", "raw", "post_mean", "target"]].to_string()
    # and the rows whose move is large enough to resolve all go the right way
    resolved = clear & (toward.abs() > mc_error)
    assert resolved.sum() > 100 and (toward[resolved] > 0).all()


def test_less_precise_rows_shrink_more_on_real_fit(post):
    """Share of the raw-to-target distance covered, on the logit scale, rises with the
    row's sampling variance."""
    p = post[(post.raw > 0.02) & (post.raw < 0.98) & ((post.target - post.raw).abs() > 0.03)].copy()
    logit = lambda x: np.log(x / (1 - x))  # noqa: E731
    p["covered"] = (logit(p.post_mean) - logit(p.raw)) / (logit(p.target) - logit(p.raw))
    p["sampling_var"] = 1.0 / (p.n_eff * p.raw * (1 - p.raw))
    for key, g in p.groupby("benchmark"):
        rho = g[["covered", "sampling_var"]].corr(method="spearman").iloc[0, 1]
        assert rho > 0.5, (key, rho)


def test_more_runs_shrink_less_controlled():
    """Twin rows with the same true score and release date, differing only in run count.
    Fitted without the family term, so the pooling target is the trend alone and nothing
    else separates the twins. The 16-run twins must cover a smaller share of the distance
    from their raw score to the target than the 1-run twins."""
    import hmodel as hm
    from variance import effective_n

    rng = np.random.default_rng(3)
    n, pairs, background = 198, 12, 60
    runs = np.r_[np.ones(pairs, int), np.full(pairs, 16), np.full(background, 8)]
    m = len(runs)
    t = np.r_[np.zeros(2 * pairs), rng.uniform(-1, 1, background)]
    # twins sit well above the trend so that shrinkage has somewhere to pull them
    p_true = np.r_[np.full(2 * pairs, 0.90), 1 / (1 + np.exp(-(0.4 + 1.0 * t[2 * pairs:] + rng.normal(0, 0.4, background))))]
    run_share = 0.4
    phi = run_share / (1 - run_share)
    covered = {1: [], 16: []}
    sampler = hm.Sampler(1, use_family=False, warmup=500, draws=1000)
    X = np.column_stack([np.ones(m), t])
    for rep in range(3):
        p_q = rng.beta((p_true * phi)[:, None], ((1 - p_true) * phi)[:, None], size=(m, n))
        q_means = rng.binomial(runs[:, None], p_q) / runs[:, None]
        score, se = q_means.mean(axis=1), q_means.std(axis=1, ddof=1) / np.sqrt(n)
        n_eff = effective_n(score, se, n)
        samples, divergences = sampler.run(X, np.zeros(m, int), score * n_eff, n_eff, seed=rep)
        assert divergences == 0
        theta = hm.flat(samples, "theta").mean(axis=0)
        target = hm.flat(samples, "target").mean(axis=0)
        raw_logit = np.log(score / (1 - score))
        share = (theta - raw_logit) / (target - raw_logit)
        covered[1] += list(share[:pairs])
        covered[16] += list(share[pairs:2 * pairs])
        assert n_eff[pairs:2 * pairs].mean() > n_eff[:pairs].mean()
    assert 0 < np.mean(covered[16]) < np.mean(covered[1]) < 1
