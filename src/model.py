"""Fit the hierarchical model per benchmark and write every table that depends on it.

Run time is about 6 minutes on 4 cores.

Outputs (reports/tables): trend_comparison, hyperparameters, trend_curve,
posterior_summary, ranking_comparison, adjacent_pairs, adjacent_summary, pairwise_top,
robust_check, model_dropped_rows. Also reports/verification/diagnostics.json.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.special import expit, log_expit, logsumexp
from scipy.stats import spearmanr

import epochdata as ed
import hmodel as hm
from variance import RHOS, TOP_N

TABLES = ed.ROOT / "reports" / "tables"
VERIF = ed.ROOT / "reports" / "verification"

TRENDS = ("linear", "spline")
DISTINGUISHABLE = 0.90
SEED = 20261211
GH_X, GH_W = np.polynomial.hermite.hermgauss(32)


# ------------------------------------------------------------------ trend comparison


def marginal_loglik(samples: dict, d: hm.BenchData, thin: int = 5) -> np.ndarray:
    """Pointwise log-likelihood with theta_m integrated out (adaptive Gauss-Hermite).
    Used with the no-family model, where rows are independent given beta and tau."""
    target = hm.flat(samples, "target")[::thin]              # (S, M)
    tau = hm.flat(samples, "tau")[::thin, None]              # (S, 1)
    succ, n_eff = d.succ[None, :], d.n_eff[None, :]
    p0 = (succ + 0.5) / (n_eff + 1.0)
    y, v = np.log(p0 / (1 - p0)), 1.0 / ((n_eff + 1.0) * p0 * (1 - p0))
    prec = 1.0 / v + 1.0 / tau**2
    center, sd = (y / v + target / tau**2) / prec, np.sqrt(1.0 / prec)
    theta = center[..., None] + np.sqrt(2.0) * sd[..., None] * GH_X          # (S, M, Q)
    loglik = succ[..., None] * log_expit(theta) + (n_eff - succ)[..., None] * log_expit(-theta)
    logprior = -0.5 * ((theta - target[..., None]) / tau[..., None]) ** 2 - np.log(tau[..., None]) - 0.5 * np.log(2 * np.pi)
    terms = loglik + logprior + GH_X**2 + np.log(GH_W) + 0.5 * np.log(2.0) + np.log(sd[..., None])
    out = logsumexp(terms, axis=-1)                                           # (S, M)
    chains = samples["tau"].shape[0]
    return out.reshape(chains, -1, out.shape[-1])


def compare_trends(d: hm.BenchData, records: list, fits: list) -> None:
    import arviz as az

    pointwise = {}
    for kind in TRENDS:
        sampler = hm.Sampler(d.n_fam, use_family=False)
        samples, div = sampler.run(hm.bench_design(d, kind), d.fam, d.succ, d.n_eff, seed=SEED)
        fits.append({"benchmark": d.key, "fit": f"trend comparison, {kind}, no family term", "divergences": div, **hm.convergence(samples)})
        ll = marginal_loglik(samples, d)
        loo = az.loo(az.from_dict({"posterior": {"tau": samples["tau"][:, ::5]}, "log_likelihood": {"y": ll}}), pointwise=True)
        pointwise[kind] = np.asarray(loo.elpd_i)
        records.append(
            {
                "benchmark": d.key, "trend": kind, "elpd_loo": float(loo.elpd), "se": float(loo.se), "p_loo": float(loo.p),
                "pareto_k_above_0.7": int((np.asarray(loo.pareto_k) > 0.7).sum()),
                "unexplained_sd": float(samples["tau"].mean()),
            }
        )
    # The likelihood omits the binomial coefficient, so only differences in elpd mean anything.
    # dse is the standard error of the summed pointwise difference between the two trends.
    diff = pointwise[TRENDS[1]] - pointwise[TRENDS[0]]
    best = max(r["elpd_loo"] for r in records[-2:])
    for rec in records[-2:]:
        rec["elpd_diff"] = rec["elpd_loo"] - best
        rec["dse"] = float(np.sqrt(len(diff) * diff.var(ddof=1)))


def choose_trend(records: list) -> str:
    """Spline only if it beats linear by more than 2 standard errors of the difference
    on some benchmark and is not worse by that margin on any. Otherwise linear."""
    t = pd.DataFrame(records).pivot(index="benchmark", columns="trend", values=["elpd_loo", "dse"])
    gain = t["elpd_loo"]["spline"] - t["elpd_loo"]["linear"]
    dse = t["dse"].max(axis=1)
    return "spline" if (gain > 2 * dse).any() and not (gain < -2 * dse).any() else "linear"


# ------------------------------------------------------------------ summaries


def interval(a: np.ndarray, axis=0):
    return np.quantile(a, 0.05, axis=axis), np.quantile(a, 0.95, axis=axis)


def posterior_table(d: hm.BenchData, samples: dict) -> tuple[pd.DataFrame, np.ndarray]:
    p = expit(hm.flat(samples, "theta"))                     # (S, M)
    lo, hi = interval(p)
    order = np.argsort(-p, axis=1)
    ranks = np.empty_like(order)
    np.put_along_axis(ranks, order, np.arange(1, p.shape[1] + 1)[None, :], axis=1)
    rank_lo, rank_hi = interval(ranks)
    r = d.rows
    out = pd.DataFrame(
        {
            "benchmark": d.key, "model_version": r.model_version, "family": r.family, "organization": r.organization,
            "release_date": r.release_date, "structure": r.structure, "runs": r.runs, "n_eff": r.n_eff,
            "raw": r.score, "stderr": r.stderr,
            "post_mean": p.mean(axis=0), "lo90": lo, "hi90": hi, "post_sd": p.std(axis=0),
            "trend": expit(hm.flat(samples, "trend")).mean(axis=0),
            "target": expit(hm.flat(samples, "target")).mean(axis=0),
        }
    )
    out["shift"] = out.post_mean - out.raw
    out["raw_rank"] = out.raw.rank(ascending=False, method="min").astype(int)
    out["post_rank"] = out.post_mean.rank(ascending=False, method="first").astype(int)
    out["rank_lo90"], out["rank_hi90"] = rank_lo.astype(int), rank_hi.astype(int)
    out["p_best"] = (ranks == 1).mean(axis=0)
    out["p_top5"] = (ranks <= 5).mean(axis=0)
    leader = int(out.post_rank.idxmin())
    out["p_leader_beats"] = (p[:, [leader]] > p).mean(axis=0)
    out.loc[leader, "p_leader_beats"] = np.nan
    out = out.join(separation(out, p))
    return out, p


def separation(post: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """For each version, how far down the ranking the nearest version sits that it can be
    told apart from: the distance in ranks and in estimated accuracy. Empty where no
    lower-ranked version reaches the threshold."""
    order = post.sort_values("post_rank").index.to_numpy()
    ps, means = p[:, order], post.post_mean.to_numpy()[order]
    ranks, gaps = np.full(len(order), np.nan), np.full(len(order), np.nan)
    for i in range(len(order) - 1):
        hit = np.flatnonzero((ps[:, [i]] > ps[:, i + 1:]).mean(axis=0) >= DISTINGUISHABLE)
        if len(hit):
            ranks[i], gaps[i] = hit[0] + 1, means[i] - means[i + 1 + hit[0]]
    return pd.DataFrame({"ranks_to_separate": ranks, "gap_to_separate": gaps}, index=order)


def ranking_row(d: hm.BenchData, post: pd.DataFrame) -> dict:
    n = int(d.rows.n_questions.iloc[0])
    raw_top = lambda k: set(post.nsmallest(k, "raw_rank").model_version)       # noqa: E731
    post_top = lambda k: set(post.nsmallest(k, "post_rank").model_version)     # noqa: E731
    shift = post["shift"].abs()
    top = post.nsmallest(TOP_N, "post_rank")
    return {
        "benchmark": d.key, "n_questions": n, "rows": len(post),
        "spearman_raw_vs_shrunken": float(spearmanr(post.raw, post.post_mean).statistic),
        "raw_ties_at_top_score": int((post.raw == post.raw.max()).sum()),
        "top10_overlap": len(raw_top(10) & post_top(10)), "top15_overlap": len(raw_top(15) & post_top(15)),
        "median_abs_shift": float(shift.median()), "p90_abs_shift": float(shift.quantile(0.9)), "max_abs_shift": float(shift.max()),
        "share_shift_over_1pt": float((shift > 0.01).mean()),
        "top15_median_abs_shift": float(top["shift"].abs().median()), "top15_max_abs_shift": float(top["shift"].abs().max()),
        "median_interval_width": float((post.hi90 - post.lo90).median()),
        "top15_median_interval_width": float((top.hi90 - top.lo90).median()),
        "leader_raw": post.loc[post.raw_rank.idxmin(), "model_version"],
        "leader_shrunken": post.loc[post.post_rank.idxmin(), "model_version"],
        "leader_p_best": float(post.loc[post.post_rank.idxmin(), "p_best"]),
        "models_with_p_best_over_5pct": int((post.p_best > 0.05).sum()),
        "not_distinguishable_from_leader": int((post.p_leader_beats < DISTINGUISHABLE).sum()),
        "median_ranks_to_separate": float(post.ranks_to_separate.median()), "median_gap_to_separate": float(post.gap_to_separate.median()),
        "top15_median_ranks_to_separate": float(top.ranks_to_separate.median()), "top15_median_gap_to_separate": float(top.gap_to_separate.median()),
    }


def adjacent_pairs(d: hm.BenchData, post: pd.DataFrame, draws_by_rho: dict) -> pd.DataFrame:
    order = post.sort_values("post_rank").index.to_numpy()
    hi, lo = order[:-1], order[1:]
    out = pd.DataFrame(
        {
            "benchmark": d.key, "position": np.arange(1, len(order)),
            "higher": post.model_version.to_numpy()[hi], "lower": post.model_version.to_numpy()[lo],
            "same_family": post.family.to_numpy()[hi] == post.family.to_numpy()[lo],
            "raw_gap": post.raw.to_numpy()[hi] - post.raw.to_numpy()[lo],
            "post_gap": post.post_mean.to_numpy()[hi] - post.post_mean.to_numpy()[lo],
        }
    )
    for rho, p in draws_by_rho.items():
        out[f"p_beats_rho{int(rho * 100):02d}"] = (p[:, hi] > p[:, lo]).mean(axis=0)
    return out


def adjacent_summary(pairs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, g in pairs.groupby("benchmark", sort=False):
        for scope, sub in (("all", g), (f"top{TOP_N}", g[g.position < TOP_N])):
            for rho in RHOS:
                col = f"p_beats_rho{int(rho * 100):02d}"
                rows.append(
                    {
                        "benchmark": key, "scope": scope, "rho": rho, "pairs": len(sub),
                        "distinguishable": int((sub[col] >= DISTINGUISHABLE).sum()),
                        "share": float((sub[col] >= DISTINGUISHABLE).mean()),
                        "median_p_beats": float(sub[col].median()),
                    }
                )
    return pd.DataFrame(rows)


def pairwise_top(d: hm.BenchData, post: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    top = post.nsmallest(TOP_N, "post_rank")
    idx = top.index.to_numpy()
    sub = p[:, idx]
    mat = (sub[:, :, None] > sub[:, None, :]).mean(axis=0)
    names = top.model_version.to_numpy()
    return pd.DataFrame(
        [{"benchmark": d.key, "row_rank": i + 1, "col_rank": j + 1, "row": names[i], "col": names[j], "p_row_beats_col": mat[i, j]}
         for i in range(len(idx)) for j in range(len(idx))]
    )


def question_share(d: hm.BenchData, comp: pd.DataFrame) -> np.ndarray:
    """Share of each row's published variance that is question sampling. Rows without a
    variance split get the benchmark's median single-run share, which is the smaller
    (conservative) choice."""
    c = comp[comp.benchmark == d.key].set_index("model_version").loc[d.rows.model_version]
    q = (c.question_se_est**2 / c.stderr**2).to_numpy()
    fallback = 1.0 - float(c.run_share_est.median())
    return np.clip(np.where(np.isfinite(q), q, fallback), 0.0, 1.0)


def hyper_rows(key: str, label: str, samples: dict) -> list[dict]:
    rows = []
    for name in ("tau", "sigma_family"):
        if name in samples:
            x = samples[name].ravel()
            rows.append({"benchmark": key, "fit": label, "parameter": name, "mean": float(x.mean()), "lo90": float(np.quantile(x, 0.05)), "hi90": float(np.quantile(x, 0.95))})
    return rows


# ------------------------------------------------------------------ main


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    VERIF.mkdir(parents=True, exist_ok=True)
    aset = pd.read_csv(ed.PROCESSED / "analysis_set.csv")
    comp = pd.read_csv(TABLES / "variance_components.csv")

    trend_cmp, fits, hypers, post_all, rank_rows, pair_frames, top_frames, curve_frames, robust_rows, dropped, coefs = [], [], [], [], [], [], [], [], [], [], []
    data = {b.key: hm.prepare(aset, b.key) for b in ed.CHOSEN}
    for d in data.values():
        dropped.append(d.dropped[["benchmark", "model_version", "score", "stderr", "reason"]])
        compare_trends(d, trend_cmp, fits)
    trend = choose_trend(trend_cmp)
    print(f"trend chosen: {trend}")

    settings = None
    for key, d in data.items():
        X = hm.bench_design(d, trend)
        sampler = hm.Sampler(d.n_fam)
        settings = sampler.settings
        samples, div = sampler.run(X, d.fam, d.succ, d.n_eff, seed=SEED)
        main_fit = {"benchmark": key, "fit": "main", "divergences": div, **hm.convergence(samples)}
        fits.append(main_fit)
        hypers += hyper_rows(key, "main", samples)
        coefs += [{"benchmark": key, "trend": trend, "coefficient": i, "mean": float(v)} for i, v in enumerate(hm.flat(samples, "beta").mean(axis=0))]
        post, p = posterior_table(d, samples)
        post_all.append(post)
        rank_rows.append(ranking_row(d, post))
        top_frames.append(pairwise_top(d, post, p))

        grid = np.linspace(d.t.min(), d.t.max(), 80)
        curve = expit(hm.flat(samples, "beta") @ hm.bench_design(d, trend, grid).T)
        lo, hi = interval(curve)
        dates = pd.Timestamp("2020-01-01") + pd.to_timedelta((grid + d.t_center) * 365.25, unit="D")
        curve_frames.append(pd.DataFrame({"benchmark": key, "date": dates.strftime("%Y-%m-%d"), "trend": curve.mean(axis=0), "lo90": lo, "hi90": hi}))

        # Sensitivity: correlation rho between models' per-question success probabilities
        # removes rho * (question share) of each row's variance from a comparison of two
        # models with similar scores. Refit with n_eff inflated accordingly.
        q = question_share(d, comp)
        draws = {0.0: p}
        for rho in RHOS[1:]:
            n_eff = d.n_eff / (1.0 - rho * q)
            s_rho, div = sampler.run(X, d.fam, d.rows.score.to_numpy() * n_eff, n_eff, seed=SEED)
            fits.append({"benchmark": key, "fit": f"sensitivity, rho = {rho}", "divergences": div, **hm.convergence(s_rho)})
            draws[rho] = expit(hm.flat(s_rho, "theta"))
        pair_frames.append(adjacent_pairs(d, post, draws))

        # Robustness: Student-t version effects instead of normal
        s_rob, div = hm.Sampler(d.n_fam, robust=True).run(X, d.fam, d.succ, d.n_eff, seed=SEED)
        fits.append({"benchmark": key, "fit": "robustness, Student-t version effects", "divergences": div, **hm.convergence(s_rob)})
        hypers += hyper_rows(key, "robust", s_rob)
        p_rob = expit(hm.flat(s_rob, "theta")).mean(axis=0)
        diff = np.abs(p_rob - post.post_mean.to_numpy())
        top_idx = post.nsmallest(TOP_N, "post_rank").index.to_numpy()
        robust_rows.append(
            {
                "benchmark": key, "max_abs_change": float(diff.max()), "median_abs_change": float(np.median(diff)),
                "top15_max_abs_change": float(diff[top_idx].max()),
                "spearman_normal_vs_robust": float(spearmanr(p_rob, post.post_mean).statistic),
            }
        )
        print(f"{key}: main fit max R-hat {main_fit['max_rhat']:.4f}, divergences {main_fit['divergences']}")

    pd.DataFrame(trend_cmp).to_csv(TABLES / "trend_comparison.csv", index=False)
    pd.DataFrame(hypers).to_csv(TABLES / "hyperparameters.csv", index=False)
    pd.DataFrame(coefs).to_csv(TABLES / "trend_coefficients.csv", index=False)
    pd.concat(curve_frames).to_csv(TABLES / "trend_curve.csv", index=False)
    pd.concat(post_all).to_csv(TABLES / "posterior_summary.csv", index=False)
    pd.DataFrame(rank_rows).to_csv(TABLES / "ranking_comparison.csv", index=False)
    pairs = pd.concat(pair_frames)
    pairs.to_csv(TABLES / "adjacent_pairs.csv", index=False)
    adjacent_summary(pairs).to_csv(TABLES / "adjacent_summary.csv", index=False)
    pd.concat(top_frames).to_csv(TABLES / "pairwise_top.csv", index=False)
    pd.DataFrame(robust_rows).to_csv(TABLES / "robust_check.csv", index=False)
    pd.concat(dropped).to_csv(TABLES / "model_dropped_rows.csv", index=False)

    fit_table = pd.DataFrame(fits)
    fit_table.to_csv(TABLES / "sampler_diagnostics.csv", index=False)
    diagnostics = {
        "trend": trend,
        "sampler": settings,
        "fits": len(fit_table),
        "max_rhat": float(fit_table.max_rhat.max()),
        "divergences": int(fit_table.divergences.sum()),
        "min_ess_bulk": float(fit_table.min_ess_bulk.min()),
        "min_ess_tail": float(fit_table.min_ess_tail.min()),
        "main_fits": fit_table[fit_table.fit == "main"].drop(columns="fit").to_dict("records"),
    }
    (VERIF / "diagnostics.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
    print(f"{len(fit_table)} fits: max R-hat {diagnostics['max_rhat']:.4f}, divergences {diagnostics['divergences']}, min bulk ESS {diagnostics['min_ess_bulk']:.0f}")


if __name__ == "__main__":
    main()
