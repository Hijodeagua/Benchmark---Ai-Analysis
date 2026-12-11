"""Variance decomposition and minimum detectable gap.

For a row with n questions scored 0/1 and K runs, the published score p and
question-clustered stderr give, exactly,

    within = p(1-p) - (n-1) stderr^2 = mean_i phat_i (1 - phat_i)

which underestimates the within-question (run-to-run) variance by the factor (K-1)/K.
`within` itself is therefore a lower bound that needs no K. The estimate uses the
inferred K, which is itself a lower bound on K, so the estimate errs high.

Writes reports/tables/variance_components.csv, variance_summary.csv,
single_run_rows.csv, min_detectable_gap.csv, min_detectable_gap_observed.csv.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

import epochdata as ed

TABLES = ed.ROOT / "reports" / "tables"

# "Told apart with 90% confidence" = P(A truly beats B) >= 0.90 under a normal
# approximation. The stricter reading (90% interval for the gap excludes zero) is
# reported alongside as gap_ci90.
Z_P90 = norm.ppf(0.90)
Z_CI90 = norm.ppf(0.95)
RHOS = [0.0, 0.25, 0.5, 0.75]
ACCURACIES = [0.5, 0.8, 0.95]
RUNS = [1, 8]
TOP_N = 15


def effective_n(score, stderr, n):
    """Binomial sample size with the same variance as the published stderr.
    Uses the n-denominator variance so a single-run row gives exactly n."""
    score, stderr = np.asarray(score, float), np.asarray(stderr, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ne = score * (1 - score) / (stderr**2 * (n - 1) / n)
    return np.where((stderr > 0) & (score > 0) & (score < 1), ne, n)


def components(aset: pd.DataFrame) -> pd.DataFrame:
    p, se, n, k = aset.score, aset.stderr, aset.n_questions, aset.runs
    verified = aset.structure == "verified"
    multi = verified & (k >= 2)
    within_lower = (p * (1 - p) - (n - 1) * se**2).clip(lower=0).where(verified)
    within_est = (within_lower * k / (k - 1)).where(multi)
    binom_var = p * (1 - p)
    out = aset[["benchmark", "model_version", "release_date", "started_at", "structure", "runs", "n_questions", "score", "stderr"]].copy()
    out["n_eff"] = effective_n(p, se, n)
    out["single_run_se"] = np.sqrt(binom_var / n)
    # run-to-run SD of one run's score with the questions held fixed
    out["run_sd_lower"] = np.sqrt(within_lower / n).where(multi)
    out["run_sd_est"] = np.sqrt(within_est / n)
    # question-sampling SE: published stderr is the K-free upper bound
    out["question_se_est"] = np.sqrt((se**2 - within_lower / (n * (k - 1))).clip(lower=0)).where(multi)
    out["question_se_upper"] = se.where(multi)
    # share of a single run's variance that is run-to-run
    with np.errstate(divide="ignore", invalid="ignore"):
        out["run_share_lower"] = (within_lower / binom_var).where(multi)
        out["run_share_est"] = (within_est / binom_var).where(multi)
    return out


def q(s: pd.Series, x: float) -> float:
    return float(s.quantile(x))


def summary(comp: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for b in ed.CHOSEN:
        c = comp[(comp.benchmark == b.key) & comp.run_sd_est.notna()]
        r = float(c.run_share_est.median())
        rows.append(
            {
                "benchmark": b.key,
                "name": b.name,
                "n_questions": b.n_questions,
                "rows_total": int((comp.benchmark == b.key).sum()),
                "rows_with_split": len(c),
                "run_sd_est_median": q(c.run_sd_est, 0.5),
                "run_sd_est_q25": q(c.run_sd_est, 0.25),
                "run_sd_est_q75": q(c.run_sd_est, 0.75),
                "run_sd_lower_median": q(c.run_sd_lower, 0.5),
                "question_se_est_median": q(c.question_se_est, 0.5),
                "question_se_upper_median": q(c.question_se_upper, 0.5),
                "single_run_se_median": q(c.single_run_se, 0.5),
                "run_share_est_median": r,
                "run_share_est_q25": q(c.run_share_est, 0.25),
                "run_share_est_q75": q(c.run_share_est, 0.75),
                "run_share_lower_median": q(c.run_share_lower, 0.5),
                # SE of a K-run mean relative to one run, at the median run share
                "se_ratio_8_runs": float(np.sqrt(1 - r + r / 8)),
                "se_ratio_infinite_runs": float(np.sqrt(1 - r)),
            }
        )
    return pd.DataFrame(rows)


def single_run_rows(comp: pd.DataFrame) -> pd.DataFrame:
    """Where the single-run rows sit: by benchmark and month the run started."""
    c = comp[comp.benchmark.isin(["gpqa_diamond", "otis_mock_aime"])].copy()
    c["start_month"] = c.started_at.str[:7].fillna("unknown")
    c["kind"] = np.where(c.structure != "verified", c.structure, np.where(c.runs == 1, "single_run", "multi_run"))
    c["released_before_2026_07"] = c.release_date < "2026-07"
    g = c.groupby(["benchmark", "start_month"])
    out = g.kind.value_counts().unstack(fill_value=0).reindex(columns=["single_run", "multi_run", "degenerate", "unverified"], fill_value=0)
    out["single_run_released_before_2026_07"] = c[c.kind == "single_run"].groupby(["benchmark", "start_month"]).released_before_2026_07.sum()
    return out.fillna(0).astype(int).reset_index()


def gap(n, accuracy, run_share, runs, rho, z):
    """Score gap at which two models are told apart. rho is the correlation between the
    two models' per-question success probabilities; it applies to the question
    component only, because run-to-run noise is independent across models."""
    per_question = accuracy * (1 - accuracy) * ((1 - run_share) * (1 - rho) + run_share / runs)
    return z * np.sqrt(2 * per_question / n)


def band_run_share(comp: pd.DataFrame, accuracy: float, half_width: float = 0.1) -> float:
    """Median run-to-run share among multi-run rows scoring within half_width of the
    accuracy. The share falls as scores rise, so one pooled value would misstate it."""
    c = comp[comp.run_share_est.notna() & ((comp.score - accuracy).abs() <= half_width)]
    return float(c.run_share_est.median())


def gap_table(comp: pd.DataFrame) -> pd.DataFrame:
    grid = sorted(set(np.unique(np.round(np.geomspace(20, 5000, 60)).astype(int))) | {b.n_questions for b in ed.CHOSEN} | {100, 500, 1000})
    share = {a: band_run_share(comp, a) for a in ACCURACIES}
    rows = [
        {
            "n_questions": n, "accuracy": a, "runs": k, "rho": rho, "run_share": share[a],
            "gap_p90": gap(n, a, share[a], k, rho, Z_P90), "gap_ci90": gap(n, a, share[a], k, rho, Z_CI90),
        }
        for n in grid for a in ACCURACIES for k in RUNS for rho in RHOS
    ]
    return pd.DataFrame(rows)


def observed_gaps(comp: pd.DataFrame) -> pd.DataFrame:
    """Gap needed between two of the current top models, from their published stderr."""
    rows = []
    for b in ed.CHOSEN:
        c = comp[comp.benchmark == b.key]
        top = c.nlargest(TOP_N, "score")
        informative = top[top.stderr > 0]
        se = float(informative.stderr.median()) if len(informative) else float("nan")
        rows.append(
            {
                "benchmark": b.key, "name": b.name, "n_questions": b.n_questions, "top_n": TOP_N,
                "top_median_score": float(top.score.median()),
                "top_score_range": float(top.score.max() - top.score.min()),
                "top_rows_with_stderr_0": int((top.stderr == 0).sum()),
                "top_median_stderr": se,
                "gap_p90": Z_P90 * np.sqrt(2) * se, "gap_ci90": Z_CI90 * np.sqrt(2) * se,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    aset = pd.read_csv(ed.PROCESSED / "analysis_set.csv")
    comp = components(aset)
    comp.to_csv(TABLES / "variance_components.csv", index=False)
    summ = summary(comp)
    summ.to_csv(TABLES / "variance_summary.csv", index=False)
    single_run_rows(comp).to_csv(TABLES / "single_run_rows.csv", index=False)
    gaps = gap_table(comp)
    gaps.to_csv(TABLES / "min_detectable_gap.csv", index=False)
    observed_gaps(comp).to_csv(TABLES / "min_detectable_gap_observed.csv", index=False)

    pd.set_option("display.width", 200)
    show = summ[["name", "rows_with_split", "run_sd_est_median", "run_sd_lower_median", "question_se_est_median", "question_se_upper_median", "run_share_est_median", "run_share_lower_median"]]
    print(show.round(4).to_string(index=False))
    shares = gaps.groupby("accuracy").run_share.first().round(3).to_dict()
    print(f"run share used in the gap curves, by accuracy: {shares}; wrote 5 tables to reports/tables/")


if __name__ == "__main__":
    main()
