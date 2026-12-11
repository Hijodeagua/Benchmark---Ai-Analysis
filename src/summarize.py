"""Collect the numbers the reports quote and write the model diagnostics report.

Reads reports/tables and reports/verification. Writes
  reports/results.json          every number quoted in the write-up and on the progress page
  reports/model_diagnostics.md  convergence, model choices, shrinkage, simulation coverage
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import epochdata as ed
import hmodel as hm
from audit import md_table
from model import DISTINGUISHABLE
from simulate import REPS, SHARED_RHO
from variance import RHOS, RUNS, TOP_N, Z_CI90, Z_P90, effective_n

REPORTS = ed.ROOT / "reports"
TABLES = REPORTS / "tables"
VERIF = REPORTS / "verification"
BATCH = ("2026-07", "2026-09")      # start-date window of the single-run batch, [from, to)
RHAT_MAX, COVERAGE_TOL = 1.01, 0.03
GAP_ACCURACY = 0.8                  # accuracy at which the minimum detectable gap is quoted
STRICT = 0.95                       # stricter threshold reported next to the 0.90 one


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv")


def pts(x: float, digits: int = 2) -> str:
    return f"{x * 100:.{digits}f}"


def single_run_facts(aset: pd.DataFrame) -> dict:
    g = aset[aset.benchmark.isin(["gpqa_diamond", "otis_mock_aime"])]
    single = g[(g.structure == "verified") & (g.runs == 1)]
    batch = single[(single.started_at >= BATCH[0]) & (single.started_at < BATCH[1])]
    since = g[g.started_at >= BATCH[1]]
    recent = g[g.release_date >= BATCH[1]]
    return {
        "rows": len(g),
        "single_run_rows": len(single),
        "batch_window_start": BATCH[0], "batch_window_end": BATCH[1],
        "single_run_by_benchmark": {k: int(v) for k, v in single.benchmark.value_counts().items()},
        "batch_rows": len(batch),
        "batch_first_start": batch.started_at.min()[:10],
        "batch_last_start": batch.started_at.max()[:10],
        "batch_released_before_window": int((batch.release_date < BATCH[0]).sum()),
        "rows_started_since_batch": len(since),
        "single_run_started_since_batch": int(((since.structure == "verified") & (since.runs == 1)).sum()),
        "multi_run_started_since_batch": int(((since.structure == "verified") & (since.runs >= 2)).sum()),
        "ceiling_started_since_batch": int((since.structure == "degenerate").sum()),
        "models_released_since_batch": len(recent),
        "single_run_models_released_since_batch": int(((recent.structure == "verified") & (recent.runs == 1)).sum()),
        "otis_released_since_batch": int((recent.benchmark == "otis_mock_aime").sum()),
        "otis_released_since_batch_at_ceiling": int(((recent.benchmark == "otis_mock_aime") & (recent.structure == "degenerate")).sum()),
    }


def raw_clearing_in_model_top(comp: pd.DataFrame, ptop: pd.DataFrame) -> int:
    """Of the top-score pairs whose published scores differ by more than their standard errors
    require, how many are also pairs in the model's top table (where their model probability is on record)."""
    top = comp.nlargest(TOP_N, "score")
    top = top[top.stderr > 0]
    names, s, e = top.model_version.to_numpy(), top.score.to_numpy(), top.stderr.to_numpy()
    i, j = np.triu_indices(len(s), 1)
    clear = np.abs(s[i] - s[j]) >= Z_P90 * np.sqrt(e[i] ** 2 + e[j] ** 2)
    in_model = set(zip(ptop.row, ptop.col))
    return int(sum((names[a], names[b]) in in_model for a, b in zip(i[clear], j[clear])))


def covered_share(post: pd.DataFrame) -> float:
    """Median share of the logit distance from published score to pooling target that the estimate moves."""
    p = post[(post.raw > 0.02) & (post.raw < 0.98) & ((post.target - post.raw).abs() > 0.01)]
    logit = lambda x: np.log(x / (1 - x))  # noqa: E731
    return float(((logit(p.post_mean) - logit(p.raw)) / (logit(p.target) - logit(p.raw))).median())


def collect() -> dict:
    aset = pd.read_csv(ed.PROCESSED / "analysis_set.csv")
    facts = json.loads((TABLES / "audit_facts.json").read_text())
    diag = json.loads((VERIF / "diagnostics.json").read_text())
    sim = json.loads((VERIF / "simulation_coverage.json").read_text())
    var, gaps, observed = table("variance_summary"), table("min_detectable_gap"), table("min_detectable_gap_observed")
    ranking, adj, hyper, robust, post = table("ranking_comparison"), table("adjacent_summary"), table("hyperparameters"), table("robust_check"), table("posterior_summary")
    coefs, dropped, pairs = table("trend_coefficients"), table("model_dropped_rows"), table("adjacent_pairs")
    trend, simsum, ptop, comp = table("trend_comparison"), table("simulation_summary"), table("pairwise_top"), table("variance_components")

    def gap(n, a, rho=0.0, runs=1, col="gap_p90"):
        return float(gaps[(gaps.n_questions == n) & (gaps.accuracy == a) & (gaps.rho == rho) & (gaps.runs == runs)][col].iloc[0])

    benchmarks = {}
    for b in ed.CHOSEN:
        v, r, o = (t[t.benchmark == b.key].iloc[0] for t in (var, ranking, observed))
        h = hyper[(hyper.benchmark == b.key) & (hyper.fit == "main")].set_index("parameter")
        a = adj[adj.benchmark == b.key]
        p = post[post.benchmark == b.key]
        fam_sizes = p.family.value_counts()
        eight = p[p.runs == 8].n_eff
        tr = trend[trend.benchmark == b.key].set_index("trend")
        benchmarks[b.key] = {
            "name": b.name, "n_questions": b.n_questions,
            "rows_in_data": int(v.rows_total), "rows_modelled": int(r["rows"]), "rows_with_variance_split": int(v.rows_with_split),
            "median_published_stderr": float(p.stderr.median()),
            "n_eff_8_run_rows": {"rows": int(len(eight)), "q25": float(eight.quantile(0.25)), "median": float(eight.median()), "q75": float(eight.quantile(0.75))},
            "answers_in_8_runs": 8 * b.n_questions,
            "families": int(len(fam_sizes)), "families_with_2plus_versions": int((fam_sizes >= 2).sum()),
            "versions_in_shared_families": int(fam_sizes[fam_sizes >= 2].sum()),
            "variance": {
                "run_sd_est": float(v.run_sd_est_median), "run_sd_lower": float(v.run_sd_lower_median),
                "question_se_est": float(v.question_se_est_median), "question_se_upper": float(v.question_se_upper_median),
                "run_share_est": float(v.run_share_est_median), "run_share_lower": float(v.run_share_lower_median),
                "se_ratio_8_runs": float(v.se_ratio_8_runs), "se_ratio_infinite_runs": float(v.se_ratio_infinite_runs),
                "se_reduction_8_runs": float(1 - v.se_ratio_8_runs),
            },
            "gap_80pct_one_run": {f"rho_{rho:g}": gap(b.n_questions, GAP_ACCURACY, rho) for rho in RHOS},
            "gap_80pct_one_run_two_sided": gap(b.n_questions, GAP_ACCURACY, col="gap_ci90"),
            "gap_80pct_eight_runs": gap(b.n_questions, GAP_ACCURACY, runs=8),
            "gap_95pct_one_run": gap(b.n_questions, 0.95),
            "top15": {
                "score_range": float(o.top_score_range), "median_stderr": None if pd.isna(o.top_median_stderr) else float(o.top_median_stderr),
                "gap_needed": None if pd.isna(o.gap_p90) else float(o.gap_p90), "rows_at_100pct": int(o.top_rows_with_stderr_0),
                # the gap at these rows' own accuracy, run count and run-to-run share (lower bound that needs no run count alongside)
                "median_score": float(o.top_median_score), "median_runs": None if pd.isna(o.top_median_runs) else float(o.top_median_runs), "rows_at_median_runs": int(o.top_rows_at_median_runs),
                "run_share_est": None if pd.isna(o.top_run_share_est) else float(o.top_run_share_est), "run_share_lower": None if pd.isna(o.top_run_share_lower) else float(o.top_run_share_lower), "band_run_share": float(o.band_run_share),
                "gap_own": None if pd.isna(o.gap_own_p90) else float(o.gap_own_p90), "gap_own_lower_share": None if pd.isna(o.gap_own_lower_share_p90) else float(o.gap_own_lower_share_p90),
                "gap_own_band_share": None if pd.isna(o.gap_own_band_share_p90) else float(o.gap_own_band_share_p90), "gap_own_one_run": None if pd.isna(o.gap_own_one_run_p90) else float(o.gap_own_one_run_p90),
                "span_over_gap_own": None if pd.isna(o.gap_own_p90) else float(o.top_score_range / o.gap_own_p90),
                "raw_pairs": int(o.raw_pairs), "raw_pairs_clearing": int(o.raw_pairs_clearing),
                "raw_pairs_clearing_in_model_top": raw_clearing_in_model_top(comp[comp.benchmark == b.key], ptop[ptop.benchmark == b.key]),
                "raw_pairs_largest_margin": None if pd.isna(o.raw_pairs_largest_margin) else float(o.raw_pairs_largest_margin),
            },
            "hyper": {name: {"mean": float(h.loc[name, "mean"]), "lo90": float(h.loc[name, "lo90"]), "hi90": float(h.loc[name, "hi90"])} for name in ("tau", "sigma_family")},
            # version SD converted from logits to accuracy at the reference accuracy (delta method)
            "tau_points_at_gap_accuracy": float(h.loc["tau", "mean"]) * GAP_ACCURACY * (1 - GAP_ACCURACY),
            "spline_minus_linear": {"elpd_diff": float(tr.loc["spline", "elpd_loo"] - tr.loc["linear", "elpd_loo"]), "dse": float(tr.dse.max()),
                                    "in_se": float((tr.loc["spline", "elpd_loo"] - tr.loc["linear", "elpd_loo"]) / tr.dse.max())},
            "trend_slope_logit_per_year": float(coefs[(coefs.benchmark == b.key) & (coefs.coefficient == 1)]["mean"].iloc[0]) if diag["trend"] == "linear" else None,
            "shrinkage": {
                "median_abs_shift": float(r.median_abs_shift), "p90_abs_shift": float(r.p90_abs_shift), "max_abs_shift": float(r.max_abs_shift),
                "share_over_1pt": float(r.share_shift_over_1pt), "top15_median_abs_shift": float(r.top15_median_abs_shift),
                "top15_median_shift": float(p.nsmallest(TOP_N, "post_rank")["shift"].median()),
                "median_share_of_distance_covered": covered_share(p),
                "spearman_raw_vs_shrunken": float(r.spearman_raw_vs_shrunken), "top10_overlap": int(r.top10_overlap), "top15_overlap": int(r.top15_overlap),
                "median_interval_width": float(r.median_interval_width), "top15_median_interval_width": float(r.top15_median_interval_width),
            },
            "ranking": {
                "leader_raw": r.leader_raw, "leader_shrunken": r.leader_shrunken, "leader_p_best": float(r.leader_p_best),
                "raw_ties_at_top_score": int(r.raw_ties_at_top_score), "not_distinguishable_from_leader": int(r.not_distinguishable_from_leader),
                "tied_for_first": int(r.not_distinguishable_from_leader) + 1,
                "tied_for_first_strict": int((p.p_leader_beats.isna() | (p.p_leader_beats < STRICT)).sum()),
                "median_adjacent_gap": float(pairs[pairs.benchmark == b.key].post_gap.median()),
                "median_ranks_to_separate": float(r.median_ranks_to_separate), "median_gap_to_separate": float(r.median_gap_to_separate),
                "top15_median_ranks_to_separate": float(r.top15_median_ranks_to_separate), "top15_median_gap_to_separate": float(r.top15_median_gap_to_separate),
            },
            "adjacent": {
                scope: {f"rho_{row.rho:g}": {"distinguishable": int(row.distinguishable), "pairs": int(row.pairs)} for row in a[a.scope == scope].itertuples()}
                for scope in ("all", f"top{TOP_N}")
            },
            "robust_top15_max_change": float(robust[robust.benchmark == b.key].top15_max_abs_change.iloc[0]),
            "robust_max_change": float(robust[robust.benchmark == b.key].max_abs_change.iloc[0]),
        }

    g, o, m = benchmarks["gpqa_diamond"], benchmarks["otis_mock_aime"], benchmarks["math_level_5"]
    top = ptop[(ptop.benchmark == "gpqa_diamond") & (ptop.row_rank < ptop.col_rank)].p_row_beats_col
    top_pairs = {"top_n": TOP_N, "pairs": int(len(top)), "ranked": int((top >= DISTINGUISHABLE).sum()), "highest_probability": float(top.max())}
    ind = simsum[simsum.scenario == "independent"].set_index("benchmark")
    # one question missed in one of 8 runs on the 45-question benchmark: the published numbers and the effective sample size they imply
    n_q, k = o["n_questions"], RUNS[-1]
    q_means = np.r_[np.ones(n_q - 1), (k - 1) / k]
    one_miss = float(effective_n(q_means.mean(), q_means.std(ddof=1) / np.sqrt(n_q), n_q))
    g0 = g["gap_80pct_one_run"]["rho_0"]
    return {
        "note": "Written by src/summarize.py. Every number quoted in reports/ and docs/ comes from here or from a table in reports/tables/.",
        "headline": [
            {"label": "Model versions that cannot be separated from the top of GPQA Diamond at 90% confidence, leader included", "value": f"{g['ranking']['tied_for_first']} of {g['rows_modelled']}"},
            {"label": f"Pairs among the top {TOP_N} on GPQA Diamond that can be ranked at 90% confidence. The highest probability is {top_pairs['highest_probability'] * 100:.0f}%.", "value": f"{top_pairs['ranked']} of {top_pairs['pairs']}"},
            {"label": f"Score gap, in points, at which the higher-scoring model is truly better with 90% probability: {GAP_ACCURACY * 100:.0f}% accuracy, one run each, on "
                      + ", ".join(f"{b['n_questions']:,}" for b in (o, g, m)) + " questions",
             "value": " / ".join(pts(b["gap_80pct_one_run"]["rho_0"], 1) for b in (o, g, m))},
        ],
        "criteria": {
            "distinguishable_probability": DISTINGUISHABLE, "strict_probability": STRICT, "z_one_sided": float(Z_P90), "z_two_sided": float(Z_CI90),
            "two_sided_ratio": float(Z_CI90 / Z_P90), "gap_accuracy": GAP_ACCURACY, "runs_reference": RUNS[-1], "correlations": RHOS, "benchmarks": len(ed.CHOSEN),
        },
        "data": {
            "retrieved_at_utc": facts["retrieved_at_utc"], "analysis_rows": facts["analysis_rows"], "rows_unverified": facts["rows_unverified"],
            "run_count_exact_share": facts["run_count_exact_share"], "run_count_half_share": facts["run_count_half_share"],
            "dropped_from_model": dropped[["benchmark", "model_version", "reason"]].to_dict("records"),
            "max_runs_searched": ed.K_MAX,
        },
        "single_run": single_run_facts(aset),
        "gpqa_top_pairs": top_pairs,
        "largest_spline_lead_in_se": max(b["spline_minus_linear"]["in_se"] for b in benchmarks.values()),
        # what an assumed correlation buys: smaller gap, and the multiple of questions that would do the same under independence
        "paired_gain": {f"rho_{rho:g}": {"gap_reduction": 1 - g["gap_80pct_one_run"][f"rho_{rho:g}"] / g0, "question_multiple": (g0 / g["gap_80pct_one_run"][f"rho_{rho:g}"]) ** 2} for rho in RHOS[1:]},
        "ceiling_example": {"runs": k, "questions": n_q, "answers": k * n_q, "correct_one_miss": k * n_q - 1, "n_eff_one_miss": one_miss, "n_eff_no_miss": n_q},
        "simulation_estimated_top15": {key: float(ind.loc[key, "coverage_estimated_top15"]) for key in benchmarks},
        "gap_run_share_by_accuracy": {f"{a:g}": float(gaps[gaps.accuracy == a].run_share.iloc[0]) for a in sorted(gaps.accuracy.unique())},
        "benchmarks": benchmarks,
        "diagnostics": diag,
        "simulation": sim,
        "math_last_release": str(post[post.benchmark == "math_level_5"].release_date.max()),
        "math_top15_pairs_rho_0_5": m["adjacent"][f"top{TOP_N}"]["rho_0.5"],
    }


# ------------------------------------------------------------------ markdown


def diagnostics_md(res: dict) -> str:
    d, sim, B = res["diagnostics"], res["simulation"], res["benchmarks"]
    fits, trend, robust, simsum, calib = table("sampler_diagnostics"), table("trend_comparison"), table("robust_check"), table("simulation_summary"), table("simulation_pair_calibration")
    names = {b.key: b.name for b in ed.CHOSEN}
    s = d["sampler"]

    ok = lambda cond: "pass" if cond else "FAIL"  # noqa: E731
    cov_ok = abs(sim["coverage"] - 0.90) <= COVERAGE_TOL
    verdict = pd.DataFrame(
        [
            ["Largest R-hat, all parameters, all fits", f"{d['max_rhat']:.4f}", f"below {RHAT_MAX}", ok(d["max_rhat"] < RHAT_MAX)],
            ["Divergent transitions, all fits", d["divergences"], "0", ok(d["divergences"] == 0)],
            ["Smallest bulk ESS / tail ESS", f"{d['min_ess_bulk']:.0f} / {d['min_ess_tail']:.0f}", "reported, no threshold set", ""],
            ["Coverage of 90% intervals in simulation", f"{sim['coverage']:.3f}", f"0.90 plus or minus {COVERAGE_TOL}", ok(cov_ok)],
        ],
        columns=["Check", "Result", "Threshold", "Verdict"],
    )

    fit_table = fits.assign(benchmark=fits.benchmark.map(names)).rename(columns={"max_rhat": "max R-hat", "min_ess_bulk": "min bulk ESS", "min_ess_tail": "min tail ESS", "n_parameters": "parameters"})
    fit_table["max R-hat"] = fit_table["max R-hat"].map("{:.4f}".format)
    for c in ("min bulk ESS", "min tail ESS"):
        fit_table[c] = fit_table[c].map("{:.0f}".format)

    tr = trend.assign(benchmark=trend.benchmark.map(names))
    tr_table = pd.DataFrame(
        {
            "benchmark": tr.benchmark, "trend": tr.trend, "ELPD difference from the better trend": tr.elpd_diff.map("{:.1f}".format),
            "SE of the difference": tr.dse.map("{:.1f}".format), "effective parameters": tr.p_loo.map("{:.1f}".format),
            "Pareto k above 0.7": tr["pareto_k_above_0.7"], "version SD (logit)": tr.unexplained_sd.map("{:.2f}".format),
        }
    )

    def row(key, f):
        return [names[key]] + f(B[key])

    data_table = pd.DataFrame(
        [row(k, lambda b: [b["n_questions"], b["rows_in_data"], b["rows_modelled"], b["families"], b["families_with_2plus_versions"], b["versions_in_shared_families"]]) for k in B],
        columns=["benchmark", "questions", "rows in data", "rows modelled", "families", "families with 2+ versions", "versions in those families"],
    )
    hyper_table = pd.DataFrame(
        [
            row(k, lambda b: [
                f"{b['hyper']['tau']['mean']:.2f} ({b['hyper']['tau']['lo90']:.2f} to {b['hyper']['tau']['hi90']:.2f})",
                f"{b['hyper']['sigma_family']['mean']:.2f} ({b['hyper']['sigma_family']['lo90']:.2f} to {b['hyper']['sigma_family']['hi90']:.2f})",
                "" if b["trend_slope_logit_per_year"] is None else f"{b['trend_slope_logit_per_year']:.2f}",
            ])
            for k in B
        ],
        columns=["benchmark", "version SD tau (90% interval)", "family SD (90% interval)", "trend slope, logits per year"],
    )
    shrink_table = pd.DataFrame(
        [
            row(k, lambda b: [
                b["n_questions"], pts(b["shrinkage"]["median_abs_shift"]), pts(b["shrinkage"]["p90_abs_shift"]), pts(b["shrinkage"]["max_abs_shift"], 1),
                f"{b['shrinkage']['share_over_1pt'] * 100:.0f}%", pts(b["shrinkage"]["top15_median_abs_shift"]),
                f"{b['shrinkage']['median_share_of_distance_covered'] * 100:.0f}%", f"{b['shrinkage']['spearman_raw_vs_shrunken']:.4f}",
                f"{b['shrinkage']['top10_overlap']} of 10", pts(b["shrinkage"]["top15_median_interval_width"], 1),
            ])
            for k in B
        ],
        columns=["benchmark", "questions", "median move", "90th percentile", "largest", "rows moving over 1 point", f"top {TOP_N} median move",
                 "median share of distance to target", "Spearman, published vs estimate", "top 10 unchanged", f"top {TOP_N} median interval width"],
    )
    pair_rows = []
    for k in B:
        for scope in ("all", f"top{TOP_N}"):
            a = B[k]["adjacent"][scope]
            pair_rows.append([names[k], "all ranks" if scope == "all" else f"top {TOP_N}", a["rho_0"]["pairs"]] + [a[f"rho_{rho:g}"]["distinguishable"] for rho in RHOS])
    pair_table = pd.DataFrame(pair_rows, columns=["benchmark", "scope", "adjacent pairs"] + [f"told apart, correlation {rho:g}" for rho in RHOS])
    lead_table = pd.DataFrame(
        [row(k, lambda b: [b["ranking"]["leader_raw"], b["ranking"]["raw_ties_at_top_score"], b["ranking"]["leader_shrunken"], f"{b['ranking']['leader_p_best']:.2f}", b["ranking"]["not_distinguishable_from_leader"]]) for k in B],
        columns=["benchmark", "top published score", "versions sharing that score", "top model estimate", "P(it is truly first)", "other versions not separable from it at 90%"],
    )
    fmt0 = lambda x: "none" if pd.isna(x) else f"{x:.0f}"  # noqa: E731
    fmt1 = lambda x: "none" if pd.isna(x) else pts(x, 1)  # noqa: E731
    sep_table = pd.DataFrame(
        [
            row(k, lambda b: [
                pts(b["ranking"]["median_adjacent_gap"]), fmt0(b["ranking"]["median_ranks_to_separate"]), fmt1(b["ranking"]["median_gap_to_separate"]),
                fmt0(b["ranking"]["top15_median_ranks_to_separate"]), fmt1(b["ranking"]["top15_median_gap_to_separate"]),
            ])
            for k in B
        ],
        columns=["benchmark", "median gap between neighbours (points)", "median ranks down to the nearest separable version", "gap at that distance (points)",
                 f"same, top {TOP_N}: ranks", f"same, top {TOP_N}: gap (points)"],
    )
    rob_table = pd.DataFrame(
        {
            "benchmark": robust.benchmark.map(names), "largest change (points)": robust.max_abs_change.map(lambda x: pts(x)),
            "median change (points)": robust.median_abs_change.map(lambda x: pts(x)), f"largest change in top {TOP_N} (points)": robust.top15_max_abs_change.map(lambda x: pts(x)),
            "Spearman, normal vs Student-t": robust.spearman_normal_vs_robust.map("{:.4f}".format),
        }
    )
    f3 = lambda x: "" if pd.isna(x) else f"{x:.3f}"  # noqa: E731
    sim_table = pd.DataFrame(
        {
            "scenario": simsum.scenario.map({"independent": "independent questions", "shared": f"shared difficulty, correlation {SHARED_RHO:g}"}),
            "benchmark": simsum.benchmark.map(names), "replicates": simsum.replicates, "intervals": simsum.intervals,
            "coverage": simsum.coverage.map(f3), "single-run rows": simsum.coverage_single_run.map(f3), "rows at 0% or 100%": simsum.coverage_boundary.map(f3),
            f"estimated top {TOP_N}": simsum.coverage_estimated_top15.map(f3), f"true top {TOP_N}": simsum.coverage_true_top15.map(f3),
            "replicate range": [f"{a:.3f} to {b:.3f}" for a, b in zip(simsum.coverage_min_replicate, simsum.coverage_max_replicate)],
        }
    )
    err_table = pd.DataFrame(
        {
            "scenario": sim_table.scenario, "benchmark": sim_table.benchmark,
            "mean abs error, published score (points)": simsum.mean_abs_error_raw.map(lambda x: pts(x, 3)), "mean abs error, model estimate (points)": simsum.mean_abs_error_shrunken.map(lambda x: pts(x, 3)),
            "divergent transitions": simsum.divergences, "fits with any": simsum.fits_with_divergences,
        }
    )
    better = int((simsum.mean_abs_error_shrunken < simsum.mean_abs_error_raw).sum())
    gain = float((1 - simsum.mean_abs_error_shrunken / simsum.mean_abs_error_raw).max())
    pair_sim = pd.DataFrame(
        {
            "scenario": simsum.scenario.map({"independent": "independent questions", "shared": f"shared difficulty, correlation {SHARED_RHO:g}"}),
            "benchmark": simsum.benchmark.map(names), "adjacent pairs": simsum.adjacent_pairs, "mean stated probability": simsum.mean_stated_p.map(f3),
            "share ordered correctly": simsum.share_correct.map(f3), "pairs called at 90%": simsum.pairs_called_at_90, "of those, correct": simsum.called_share_correct.map(f3),
        }
    )
    calib_table = pd.DataFrame(
        {
            "scenario": calib.scenario.map({"independent": "independent questions", "shared": f"shared difficulty, correlation {SHARED_RHO:g}"}),
            "stated probability": calib.bin, "pairs": calib.pairs, "mean stated": calib.mean_stated.map(f3), "share correct": calib.share_correct.map(f3),
        }
    )
    dropped = pd.DataFrame(res["data"]["dropped_from_model"])
    dropped["benchmark"] = dropped.benchmark.map(names)
    sh = sim["shared_questions"]
    g, o, m = B["gpqa_diamond"], B["otis_mock_aime"], B["math_level_5"]
    worst_tail = fits.loc[fits.min_ess_tail.idxmin()]
    sr, ce = res["single_run"], res["ceiling_example"]

    # facts behind sentences that are not simple fill-ins; the build stops if one no longer holds
    wide = trend.pivot(index="benchmark", columns="trend", values=["elpd_loo", "dse"])
    spline_lead = ((wide["elpd_loo"]["spline"] - wide["elpd_loo"]["linear"]) / wide["dse"].max(axis=1)).sort_values()
    family_larger = [names[k] for k in B if B[k]["hyper"]["sigma_family"]["mean"] > B[k]["hyper"]["tau"]["mean"]]
    family_smaller = [names[k] for k in B if names[k] not in family_larger]
    assert o["shrinkage"]["median_abs_shift"] > g["shrinkage"]["median_abs_shift"] > m["shrinkage"]["median_abs_shift"]
    t = g["top15"]
    assert 0.8 < t["span_over_gap_own"] < 1.25                                   # "about one gap wide"
    assert 0 < t["raw_pairs_clearing"] and t["raw_pairs_largest_margin"] < 0.10  # "narrowly"
    assert res["gpqa_top_pairs"]["ranked"] == 0                                  # "none in the model"
    assert t["raw_pairs_clearing_in_model_top"] == t["raw_pairs_clearing"]       # the same pairs are in figure 2
    top = table("variance_components").query("benchmark == 'gpqa_diamond'").nlargest(TOP_N, "score").score.to_numpy()
    i, j = np.triu_indices(len(top), 1)
    assert int((np.abs(top[i] - top[j]) >= t["gap_own"]).sum()) == t["raw_pairs_clearing"]  # same count against the one gap the write-up quotes
    assert pts(t["gap_own"], 1) == pts(t["gap_needed"], 1) == pts(t["gap_own_lower_share"], 1)  # the three routes agree to 0.1 point
    assert t["run_share_est"] < t["band_run_share"] and t["gap_own_band_share"] < t["gap_own"]
    assert g["shrinkage"]["top15_median_shift"] < 0
    assert all(v["distinguishable"] == 0 for scope in o["adjacent"].values() for v in scope.values())
    shared_calib = calib[calib.scenario == "shared"]
    assert (shared_calib.share_correct >= shared_calib.mean_stated).all()
    ind = simsum[simsum.scenario == "independent"].set_index("benchmark")
    top_est_by_bench = ", ".join(f"{ind.loc[k, 'coverage_estimated_top15']:.3f} on {names[k]}" for k in B)
    assert ind.coverage_estimated_top15.idxmin() == "otis_mock_aime" and ind.loc["otis_mock_aime", "coverage_estimated_top15"] < 0.90 - COVERAGE_TOL

    return f"""# Model diagnostics

Written by `src/summarize.py` from `reports/tables/` and `reports/verification/`. Regenerate with `make all`.

## 1. Verdict

{md_table(verdict)}

{d['fits']} fits in total: {len(ed.CHOSEN)} main fits, {len(ed.CHOSEN) * 2} for the trend comparison, {len(ed.CHOSEN) * (len(RHOS) - 1)} for the correlation sensitivity and {len(ed.CHOSEN)} for the Student-t check. The thresholds apply to these. The simulation ran {sim['fits']} further, shorter fits; {sim['fits_with_divergences']} of them had divergent transitions, {sim['divergences']} in {sim['draws']:,} draws (section 9).

## 2. The model

One model per benchmark. For model version m, released at time t_m, in family g(m):

```
theta_m   ~ Normal(b0 + b1 * t_m + family_g(m), tau)       logit of true accuracy
family_g  ~ Normal(0, sigma_family)
s_m       ~ quasi-Binomial(n_eff_m, inv_logit(theta_m))    s_m = score_m * n_eff_m
b0, b1    ~ Normal(0, {hm.PRIOR_COEF_SD:g})
tau, sigma_family ~ HalfNormal({hm.PRIOR_SCALE_SD:g})
```

- **Likelihood.** `n_eff` is the binomial sample size whose variance equals the published standard error. Epoch's standard error is clustered by question, so the {g['n_eff_8_run_rows']['rows']} GPQA Diamond rows with 8 runs count as {g['n_eff_8_run_rows']['q25']:.0f} to {g['n_eff_8_run_rows']['q75']:.0f} effective questions (middle half of rows, median {g['n_eff_8_run_rows']['median']:.0f}), not {g['answers_in_8_runs']:,}. A single-run row gets exactly the number of questions. The term enters the log density as `s log p + (n_eff - s) log(1 - p)` with non-integer counts.
- **Rows at 100% or 0%.** Their published standard error is 0, so the run count cannot be recovered. They enter as n of n questions (one run's worth of evidence). This is the conservative choice and it has a visible side effect on OTIS, described in section 11.
- **Rows with irregular scores.** The {res['data']['rows_unverified']} rows whose run count could not be checked enter with their published standard error like every other row. They are left out of the variance decomposition only.
- **Pooling.** Estimates are pulled toward a release-date trend plus a family effect, not toward one benchmark mean. Family is `model_group` from Epoch's `model_metadata.csv`, which matched every row. It groups the same underlying model at different reasoning settings.
- **Sampler.** NUTS in NumPyro, {s['chains']} chains, {s['warmup']:,} warmup and {s['draws']:,} retained draws per chain, target acceptance {s['target_accept']}, centered parameterization, chains started at the smoothed empirical logits. The simulation fits use {sim['sampler']['warmup']} warmup and {sim['sampler']['draws']} draws per chain.

Rows and families:

{md_table(data_table)}

Rows left out of the model because they have no release date, so no place on the trend:

{md_table(dropped)}

## 3. Convergence, fit by fit

{md_table(fit_table)}

The lowest tail ESS ({worst_tail.min_ess_tail:.0f}) is in the {names[worst_tail.benchmark]} fit "{worst_tail.fit}". It is one hyperparameter in one sensitivity fit, with R-hat {worst_tail.max_rhat:.4f}. The main fits have a smallest bulk ESS of {min(f['min_ess_bulk'] for f in d['main_fits']):.0f}.

## 4. Trend: linear or spline

Both trends were fitted without the family term and compared by PSIS-LOO on the marginal likelihood of each row (theta integrated out by adaptive Gauss-Hermite quadrature, 32 nodes). The spline is a cubic B-spline with {hm.N_INTERIOR_KNOTS} interior knots at quantiles of the release dates.

{md_table(tr_table)}

Rule, fixed in `model.choose_trend`: use the spline only if it beats the linear trend by more than 2 standard errors of the difference on some benchmark and is not worse by that margin on any. The trend used is **{d['trend']}** on the logit scale. The spline's largest lead is {spline_lead.iloc[-1]:.1f} standard errors of the difference, on {names[spline_lead.index[-1]]}; on {names[spline_lead.index[0]]} it is {'behind' if spline_lead.iloc[0] < 0 else 'ahead'} by {abs(spline_lead.iloc[0]):.1f}. During development the spline version of one Student-t fit also reached an R-hat of 1.011, a second and weaker reason to prefer the simpler trend.

## 5. Hyperparameters

{md_table(hyper_table)}

`tau` is the spread of model versions around trend plus family, on the logit scale. At 80% accuracy one logit is 16 points, so the GPQA Diamond value of {g['hyper']['tau']['mean']:.2f} is about {g['hyper']['tau']['mean'] * 16:.0f} points. The family SD is larger than the version SD on {' and '.join(family_larger) or 'no benchmark'}{' and smaller on ' + ' and '.join(family_smaller) if family_smaller else ''}. Either way it is far from zero, so the family term is doing real work: versions of one model resemble each other more than they resemble other models of the same date.

## 6. How much pooling moves the estimates

All figures are in percentage points of accuracy unless marked.

{md_table(shrink_table)}

Plainly: pooling changes little. The median move is {pts(g['shrinkage']['median_abs_shift'])} points at 198 questions and {pts(m['shrinkage']['median_abs_shift'])} points at 1,324. It is largest at 45 questions, where the median is {pts(o['shrinkage']['median_abs_shift'])} points and {o['shrinkage']['share_over_1pt'] * 100:.0f}% of rows move more than 1 point. The ranking by model estimate is almost the ranking by published score (Spearman at least {min(B[k]['shrinkage']['spearman_raw_vs_shrunken'] for k in B):.3f}). The low "top 10 unchanged" count on OTIS comes from the ceiling: {o['ranking']['raw_ties_at_top_score']} versions are tied at the top published score, so the published top 10 is arbitrary, and the model places 8-run rows just below 100% above them (section 11).

The reason is that the published scores are precise relative to how much models differ. "Share of distance to target" is the fraction of the gap between published score and pooling target that the estimate closes, on the logit scale: a median of {g['shrinkage']['median_share_of_distance_covered'] * 100:.0f}% on GPQA Diamond and {m['shrinkage']['median_share_of_distance_covered'] * 100:.0f}% on MATH Level 5.

What the model adds is therefore not a new ranking. It adds intervals that account for both the sampling error and the spread of models, a downward correction for the leaders on GPQA Diamond, {pts(-g['shrinkage']['top15_median_shift'])} points at the median of the top {TOP_N} (the highest published scores are partly luck), and probabilities for pairwise comparisons.

## 7. Rankings and pairwise comparisons

"Told apart" means the posterior probability that the higher-ranked version is truly better is at least {DISTINGUISHABLE:.2f}.

{md_table(pair_table)}

{md_table(lead_table)}

Adjacent ranks are close by construction, so the count of adjacent pairs mostly reflects how crowded the table is: the median gap between neighbours on GPQA Diamond is {pts(g['ranking']['median_adjacent_gap'])} points. A more useful question is how far down the table one has to go from a given version to find one it can be told apart from.

{md_table(sep_table)}

**The gap at the top of GPQA Diamond.** The general curves in figure 3 are drawn at fixed accuracy levels with one run per model. The top {TOP_N} published scores on GPQA Diamond sit at a median of {t['median_score'] * 100:.1f}%, and {t['rows_at_median_runs']} of the {TOP_N} have {t['median_runs']:.0f} runs. At that accuracy and run count the minimum detectable gap is {pts(t['gap_own'])} points, using these rows' own run-to-run share of {t['run_share_est'] * 100:.0f}% ({t['run_share_lower'] * 100:.0f}% as the lower bound that needs no run count, which gives {pts(t['gap_own_lower_share'])}). Their published standard errors give {pts(t['gap_needed'])} points directly, with no formula. With one run each it would be {pts(t['gap_own_one_run'])}, so the extra runs buy little here. The run-to-run share used for the general curves near this accuracy is {t['band_run_share'] * 100:.0f}%, taken over all three benchmarks; it does not hold for these rows and would give {pts(t['gap_own_band_share'])} points, which understates the gap. The {TOP_N} scores span {pts(t['score_range'])} points, {t['span_over_gap_own']:.2f} times the gap. On published scores alone, {t['raw_pairs_clearing']} of the {t['raw_pairs']} pairs differ by more than their own standard errors require, the largest by {t['raw_pairs_largest_margin'] * 100:.0f}% over the gap needed. In the model, which pulls the leaders down, {res['gpqa_top_pairs']['ranked']} of the {res['gpqa_top_pairs']['pairs']} pairs among its top {TOP_N} reach {DISTINGUISHABLE:.2f}.

**The correlation columns.** All models answer the same questions, so the question-sampling part of their errors is positively correlated and partly cancels in a comparison. The model treats rows as independent, which makes every pairwise probability conservative (closer to 0.5 than it should be). The published data cannot say how strong the correlation is, because that needs per-question results. The columns show what happens under an assumed correlation between two models' per-question success probabilities. Each is a refit with `n_eff` divided by `1 - correlation * q`, where q is the question-sampling share of that row's published variance. Run-to-run noise is independent across models and is left alone. Rows with no variance split get the benchmark's median single-run share. This adjustment is right for two models with similar scores, which adjacent ranks are, and it makes the individual intervals too narrow, so only the pairwise columns should be read from those fits. Correlation 0 is the result reported everywhere else.

## 8. Robustness: Student-t version effects

Refit with `theta_m ~ StudentT({hm.ROBUST_DF:g}, trend + family, tau)` so that an unusual version is not pulled as hard.

{md_table(rob_table)}

The estimates for the top {TOP_N} change by at most {pts(max(B[k]['robust_top15_max_change'] for k in B))} points. The largest change anywhere is {pts(max(B[k]['robust_max_change'] for k in B), 1)} points.

## 9. Simulation check of the intervals

For each replicate, true accuracies are drawn from the fitted hierarchy (posterior-mean trend, family SD and version SD) with the real release dates, families, question counts and run counts. Per-question success probabilities are drawn from a Beta distribution matched to the benchmark's observed split between question variance and run-to-run variance, then K runs of 0/1 outcomes per question. Each simulated model is reduced to a score and a question-clustered standard error, exactly what Epoch publishes, and the same model code is fitted. Rows whose real run count is unknown get the benchmark's median.

Two scenarios. "Independent questions" matches the model's assumption ({REPS['independent']} replicates per benchmark). "Shared difficulty" draws per-question probabilities through a Gaussian copula with correlation {SHARED_RHO:g}, so models find the same questions hard ({REPS['shared']} replicates per benchmark).

**Coverage of 90% intervals: {sim['coverage']:.3f}** over {sim['intervals']:,} intervals in the independent scenario.

{md_table(sim_table)}

Reading the table:

- Coverage by benchmark is {', '.join(f"{sim['by_benchmark'][k]:.3f}" for k in B)}, each within {COVERAGE_TOL} of 0.90. The truths come from the fitted prior, which is the favourable case for a Bayesian interval. The check is mainly of the likelihood approximation (`n_eff`) and of the rows at the boundary.
- Single-run rows are covered at {sim['coverage_single_run_rows']:.3f} and rows at 0% or 100% at {sim['coverage_boundary_rows']:.3f}, so neither special case is where coverage is lost.
- **The top of the ranking is covered less well, and on OTIS badly.** For the {TOP_N} versions the model ranks highest, the rows a reader looks at first, coverage is {top_est_by_bench}. For the {TOP_N} versions that are truly best it is {sim['coverage_true_top15_rows']:.3f} overall, which is expected to fall short because pooling pulls the best versions down toward the trend. The OTIS figure is a real defect. The likely cause, which I have not tested separately: near the ceiling a row's published standard error rests on one or two missed questions, so it understates question-sampling error and `n_eff` overstates the evidence. With {ce['runs']} runs of {ce['questions']} questions, {ce['correct_one_miss']} correct answers of {ce['answers']} get {ce['n_eff_one_miss']:.0f} effective questions while {ce['answers']} of {ce['answers']} get {ce['n_eff_no_miss']}. Smoothing the standard errors toward a benchmark-level variance function would be the standard remedy. It is not done here.
- Shared question difficulty leaves average coverage of single-model intervals at {sh['coverage']:.3f}, because correlation between models does not change any one model's sampling error. It does make replicates differ more: coverage within a single replicate ran from {sh['coverage_lowest_replicate']:.3f} to {sh['coverage_highest_replicate']:.3f}. When every model sees the same hard questions, all the intervals can miss in the same direction. The real data is one such replicate.

{md_table(err_table)}

The model estimate has a smaller mean absolute error than the published score in {better} of the {len(simsum)} rows, by at most {gain * 100:.1f}%. That is the size of the gain from pooling here. The divergent transitions are in the short simulation fits only.

Adjacent pairs in the simulated rankings:

{md_table(pair_sim)}

{md_table(calib_table)}

With independent questions, pairs the model calls at 90% or more are ordered correctly {sim['pairs_called_share_correct'] * 100:.1f}% of the time ({sim['pairs_called_at_90']:,} pairs). With shared difficulty the figure is {sh['pairs_called_share_correct'] * 100:.1f}% ({sh['pairs_called_at_90']:,} pairs), and the stated probabilities run below the share correct. This is the direction claimed in section 7: ignoring the correlation understates how often the higher-ranked model is truly better.

## 10. Direction of shrinkage (verification check 4)

The brief asked for a test that estimates lie between the raw score and the benchmark mean and that rows with more runs shrink less. The pooling target is now trend plus family, so `tests/test_shrinkage.py` tests against that target instead of one benchmark mean:

1. every estimate lies between the published score and its pooling target (tolerance 0.2 points for Monte Carlo error and the curvature of the logit);
2. no estimate moves away from its target by more than Monte Carlo error, and every move large enough to resolve is toward the target. The first version of this test had no allowance and failed on one row of MATH Level 5 that has about 2,500 effective questions and moved 0.01 points;
3. on the real fits, the share of the distance covered rises with the row's sampling variance (Spearman above 0.5 on each benchmark);
4. in a controlled synthetic fit with twin rows that differ only in run count, the 16-run twins move less than the 1-run twins.

`make all` runs these and `docs/status.json` records the result.

## 11. Known weak points

1. **OTIS Mock AIME at the ceiling.** {o['ranking']['raw_ties_at_top_score']} versions score 100% with a standard error of 0. They enter as 45 of 45, so the model ranks 8-run rows at {ce['correct_one_miss'] / ce['answers'] * 100:.1f}% above them (figure 1, middle panel). If those rows really have 8 runs, they belong on top. In simulation the intervals for the top {TOP_N} on OTIS cover {ind.loc['otis_mock_aime', 'coverage_estimated_top15'] * 100:.0f}% instead of 90% (section 9), so they are too narrow. The order among the {o['ranking']['tied_for_first']} OTIS versions that cannot be separated from the leader is not informative either way, and no adjacent pair on OTIS can be told apart at any assumed correlation.
2. **Run counts are inferred.** The smallest run count consistent with a row's score and standard error equals the true count in about {res['data']['run_count_exact_share'] * 100:.0f}% of simulated rows and half of it in about {res['data']['run_count_half_share'] * 100:.0f}%. The ranking model does not use run counts, only standard errors. The variance split does, which is why every variance estimate is reported with a lower bound that needs no run count.
3. **Single-run rows.** {sr['single_run_rows']} of {sr['rows']} rows on GPQA Diamond and OTIS have one run, so their run-to-run variance cannot be estimated. {sr['batch_rows']} of them were started between {sr['batch_first_start']} and {sr['batch_last_start']}, and {sr['batch_released_before_window']} of those are models released before July 2026. No row started since September 2026 has a single run ({sr['multi_run_started_since_batch']} have two or more, {sr['ceiling_started_since_batch']} are at 100% on OTIS).
4. **The correlation sensitivity is an approximation**, as described in section 7. It assumes one correlation for every pair and similar scores within a pair.
5. **Family effects rest on few versions.** On GPQA Diamond {g['families_with_2plus_versions']} of {g['families']} families have more than one version. For the rest the family and version effects are separated only by the priors.
6. **A linear trend on the logit scale** cannot represent a change of pace. The spline was not clearly better, but it was not clearly worse.
7. **MATH Level 5 stops in 2025.** Its newest model was released on {res['math_last_release']}, so its ranking says nothing about current models.
8. **The minimum detectable gap** is the observed score gap at which the probability that the higher-scoring model is truly better reaches {DISTINGUISHABLE:.2f}. It uses a normal approximation, a flat prior on the true gap, the same accuracy for both models, and one run-to-run share per accuracy level ({', '.join(f'{float(v) * 100:.0f}% at {float(k) * 100:.0f}% accuracy' for k, v in res['gap_run_share_by_accuracy'].items())}), taken as the median over multi-run rows scoring within 10 points of that level. The share is lower among the GPQA Diamond top {TOP_N}, so their gap is computed from their own share (section 7).
"""


def main() -> None:
    res = collect()
    (REPORTS / "results.json").write_text(json.dumps(res, indent=2) + "\n")
    (REPORTS / "model_diagnostics.md").write_text(diagnostics_md(res))
    print("wrote reports/results.json and reports/model_diagnostics.md")
    for h in res["headline"]:
        print(f"  {h['label']}: {h['value']}")


if __name__ == "__main__":
    main()
