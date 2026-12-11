"""Simulation check: do the model's 90% intervals cover known truths about 90% of the time?

Run time is about 9 minutes on 4 cores.

For each benchmark and replicate:
  1. Draw true abilities from the fitted hierarchy (trend, family and version effects at
     their posterior means), with the real release dates, families, question counts and
     run counts. Rows whose run count is unknown get the benchmark's median.
  2. Draw per-question success probabilities with the benchmark's observed split between
     question variance and run-to-run variance, then K runs of 0/1 outcomes per question.
  3. Reduce to score and question-clustered stderr exactly as the published data, and fit
     the same model through the same code path.

Scenario "independent" matches the model: each model's question-level probabilities are
drawn separately. Scenario "shared" makes models find the same questions hard (Gaussian
copula, correlation SHARED_RHO), which the model ignores. It shows what the independence
assumption does to intervals and to pairwise probabilities.

Writes reports/verification/simulation_coverage.json and reports/tables/simulation_*.csv.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import beta as beta_dist
from scipy.stats import norm

import epochdata as ed
import hmodel as hm
from variance import TOP_N, effective_n

TABLES = ed.ROOT / "reports" / "tables"
VERIF = ed.ROOT / "reports" / "verification"

REPS = {"independent": 40, "shared": 20}
SHARED_RHO = 0.5
SAMPLER = {"warmup": 500, "draws": 500, "chains": 4}
SEED = 7
CALLED = 0.90


def truth(d: hm.BenchData, trend: str, coef: np.ndarray, sigma_family: float, tau: float, rng) -> np.ndarray:
    family = rng.normal(0.0, sigma_family, d.n_fam)
    theta = hm.bench_design(d, trend) @ coef + family[d.fam] + rng.normal(0.0, tau, len(d.rows))
    return expit(theta)


def simulate_scores(p_true, runs, n, run_share, rng, shared_rho=0.0):
    """Published-style (score, stderr) per model from question-level 0/1 outcomes."""
    phi = run_share / (1.0 - run_share)          # Beta(p phi, (1-p) phi): E[p_i(1-p_i)] = run_share p(1-p)
    a, b = (p_true * phi)[:, None], ((1.0 - p_true) * phi)[:, None]
    m = len(p_true)
    if shared_rho > 0:
        z = np.sqrt(shared_rho) * rng.normal(size=(1, n)) + np.sqrt(1.0 - shared_rho) * rng.normal(size=(m, n))
        p_q = beta_dist.ppf(norm.cdf(z), a, b)
    else:
        p_q = rng.beta(a, b, size=(m, n))
    q_means = rng.binomial(runs[:, None], np.clip(p_q, 0.0, 1.0)) / runs[:, None]
    return q_means.mean(axis=1), q_means.std(axis=1, ddof=1) / np.sqrt(n)


def one_benchmark(b: ed.Benchmark, aset, comp, coefs, hypers, trend, scenario, rng, records, pair_records, fit_records):
    d = hm.prepare(aset, b.key)
    coef = coefs[coefs.benchmark == b.key].sort_values("coefficient")["mean"].to_numpy()
    h = hypers[(hypers.benchmark == b.key) & (hypers.fit == "main")].set_index("parameter")["mean"]
    c = comp[comp.benchmark == b.key]
    run_share = float(c.run_share_est.median())
    verified = d.rows.runs.notna()
    runs = d.rows.runs.fillna(d.rows.runs[verified].median()).astype(int).to_numpy()
    X = hm.bench_design(d, trend)
    sampler = hm.Sampler(d.n_fam, **SAMPLER)
    rho = SHARED_RHO if scenario == "shared" else 0.0

    for rep in range(REPS[scenario]):
        p_true = truth(d, trend, coef, float(h["sigma_family"]), float(h["tau"]), rng)
        score, se = simulate_scores(p_true, runs, b.n_questions, run_share, rng, rho)
        n_eff = effective_n(score, se, b.n_questions)
        samples, div = sampler.run(X, d.fam, score * n_eff, n_eff, seed=int(rng.integers(2**31)))
        p = expit(hm.flat(samples, "theta"))
        lo, hi = np.quantile(p, 0.05, axis=0), np.quantile(p, 0.95, axis=0)
        covered = (lo <= p_true) & (p_true <= hi)
        top = np.argsort(-p_true)[:TOP_N]                 # conditions on the truth: shrinkage works against these rows
        top_est = np.argsort(-p.mean(axis=0))[:TOP_N]     # conditions on the data: the rows a reader of the ranking sees on top
        records.append(
            {
                "benchmark": b.key, "scenario": scenario, "rep": rep, "rows": len(p_true), "covered": int(covered.sum()),
                "single_run_rows": int((runs == 1).sum()), "single_run_covered": int(covered[runs == 1].sum()),
                "boundary_rows": int(((score == 0) | (score == 1)).sum()), "boundary_covered": int(covered[(score == 0) | (score == 1)].sum()),
                "top_rows": TOP_N, "top_covered": int(covered[top].sum()), "top_est_covered": int(covered[top_est].sum()),
                "mean_abs_error_raw": float(np.abs(score - p_true).mean()), "mean_abs_error_shrunken": float(np.abs(p.mean(axis=0) - p_true).mean()),
            }
        )
        order = np.argsort(-p.mean(axis=0))
        hi_i, lo_i = order[:-1], order[1:]
        stated = (p[:, hi_i] > p[:, lo_i]).mean(axis=0)
        correct = p_true[hi_i] > p_true[lo_i]
        pair_records.append(pd.DataFrame({"benchmark": b.key, "scenario": scenario, "stated": stated, "correct": correct}))
        fit_records.append({"benchmark": b.key, "scenario": scenario, "rep": rep, "divergences": div})


def main() -> None:
    aset = pd.read_csv(ed.PROCESSED / "analysis_set.csv")
    comp = pd.read_csv(TABLES / "variance_components.csv")
    coefs = pd.read_csv(TABLES / "trend_coefficients.csv")
    hypers = pd.read_csv(TABLES / "hyperparameters.csv")
    trend = coefs.trend.iloc[0]
    rng = np.random.default_rng(SEED)

    records, pair_frames, fit_records = [], [], []
    for scenario in REPS:
        for b in ed.CHOSEN:
            one_benchmark(b, aset, comp, coefs, hypers, trend, scenario, rng, records, pair_frames, fit_records)
            done = pd.DataFrame(records)
            g = done[(done.benchmark == b.key) & (done.scenario == scenario)]
            print(f"{scenario:11s} {b.key:15s} coverage {g.covered.sum() / g.rows.sum():.3f} over {len(g)} replicates")

    reps = pd.DataFrame(records)
    reps.to_csv(TABLES / "simulation_replicates.csv", index=False)
    pairs = pd.concat(pair_frames, ignore_index=True)

    def cover(g, rows="rows", covered="covered"):
        return float(g[covered].sum() / g[rows].sum()) if g[rows].sum() else None

    fits = pd.DataFrame(fit_records)
    summary_rows = []
    for (scenario, key), g in reps.groupby(["scenario", "benchmark"], sort=False):
        pr = pairs[(pairs.scenario == scenario) & (pairs.benchmark == key)]
        called = pr[pr.stated >= CALLED]
        f = fits[(fits.scenario == scenario) & (fits.benchmark == key)]
        summary_rows.append(
            {
                "scenario": scenario, "benchmark": key, "replicates": len(g), "intervals": int(g.rows.sum()),
                "coverage": cover(g), "coverage_single_run": cover(g, "single_run_rows", "single_run_covered"),
                "coverage_boundary": cover(g, "boundary_rows", "boundary_covered"),
                "coverage_true_top15": cover(g, "top_rows", "top_covered"), "coverage_estimated_top15": cover(g, "top_rows", "top_est_covered"),
                "coverage_min_replicate": float((g.covered / g.rows).min()), "coverage_max_replicate": float((g.covered / g.rows).max()),
                "adjacent_pairs": len(pr), "mean_stated_p": float(pr.stated.mean()), "share_correct": float(pr.correct.mean()),
                "pairs_called_at_90": len(called), "called_share_correct": float(called.correct.mean()) if len(called) else None,
                "mean_abs_error_raw": float(g.mean_abs_error_raw.mean()), "mean_abs_error_shrunken": float(g.mean_abs_error_shrunken.mean()),
                "divergences": int(f.divergences.sum()), "fits_with_divergences": int((f.divergences > 0).sum()),
            }
        )
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(TABLES / "simulation_summary.csv", index=False)

    pairs["bin"] = pd.cut(pairs.stated, [0.5, 0.6, 0.7, 0.8, 0.9, 1.0], include_lowest=True).astype(str)
    calib = pairs.groupby(["scenario", "bin"], sort=True).agg(pairs=("correct", "size"), mean_stated=("stated", "mean"), share_correct=("correct", "mean")).reset_index()
    calib.to_csv(TABLES / "simulation_pair_calibration.csv", index=False)

    ind, sh = reps[reps.scenario == "independent"], reps[reps.scenario == "shared"]
    pi, psh = pairs[pairs.scenario == "independent"], pairs[pairs.scenario == "shared"]
    out = {
        "coverage": cover(ind),
        "target": 0.90,
        "intervals": int(ind.rows.sum()),
        "replicates_per_benchmark": REPS["independent"],
        "by_benchmark": {r.benchmark: r.coverage for r in summary[summary.scenario == "independent"].itertuples()},
        "coverage_single_run_rows": cover(ind, "single_run_rows", "single_run_covered"),
        "coverage_boundary_rows": cover(ind, "boundary_rows", "boundary_covered"),
        "coverage_true_top15_rows": cover(ind, "top_rows", "top_covered"),
        "coverage_estimated_top15_rows": cover(ind, "top_rows", "top_est_covered"),
        "pairs_called_at_90": int((pi.stated >= CALLED).sum()),
        "pairs_called_share_correct": float(pi[pi.stated >= CALLED].correct.mean()),
        "shared_questions": {
            "rho": SHARED_RHO,
            "replicates_per_benchmark": REPS["shared"],
            "coverage": cover(sh),
            "coverage_lowest_replicate": float((sh.covered / sh.rows).min()),
            "coverage_highest_replicate": float((sh.covered / sh.rows).max()),
            "pairs_mean_stated_p": float(psh.stated.mean()),
            "pairs_share_correct": float(psh.correct.mean()),
            "pairs_called_at_90": int((psh.stated >= CALLED).sum()),
            "pairs_called_share_correct": float(psh[psh.stated >= CALLED].correct.mean()),
        },
        "independent_pairs_mean_stated_p": float(pi.stated.mean()),
        "independent_pairs_share_correct": float(pi.correct.mean()),
        "sampler": SAMPLER,
        "divergences": int(fits.divergences.sum()),
        "fits_with_divergences": int((fits.divergences > 0).sum()),
        "draws": int(len(fits) * SAMPLER["chains"] * SAMPLER["draws"]),
        "fits": len(fits),
        "seed": SEED,
    }
    VERIF.mkdir(parents=True, exist_ok=True)
    (VERIF / "simulation_coverage.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"independent: coverage {out['coverage']:.3f} over {out['intervals']} intervals; shared questions: {out['shared_questions']['coverage']:.3f}")


if __name__ == "__main__":
    main()
