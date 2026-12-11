"""Write reports/writeup.md, reports/writeup_plain.md and reports/explainer_notes.md.

The documents are templates with named placeholders. FACTS binds each placeholder to a
path into reports/results.json and a format, so no number in any of them is typed by
hand. The only other input is BYLINE, the author and date shown under the two titles. reports/tables/writeup_numbers.csv lists every placeholder used, with its text and
source. tests/test_writeup_numbers.py checks that the templates contain no typed digits
and that the files on disk are what the templates render to.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime

import epochdata as ed

REPORTS = ed.ROOT / "reports"
TRACE = REPORTS / "tables" / "writeup_numbers.csv"
# Shown under the title of both write-ups. Fixed, so that a rebuild on a later day gives the same files.
BYLINE = {"author": "Tremayne Watterson", "date": "2026-12-11"}


def _date(v: str, fmt: str) -> str:
    return datetime.strptime(v[:10] if len(v) > 7 else v + "-01", "%Y-%m-%d").strftime(fmt).lstrip("0")


FORMATS = {
    "int": lambda v: f"{int(round(v)):,}",
    "pts0": lambda v: f"{v * 100:.0f}",            # proportion to percentage points
    "pts1": lambda v: f"{v * 100:.1f}",
    "pts2": lambda v: f"{v * 100:.2f}",
    "pts2abs": lambda v: f"{abs(v) * 100:.2f}",
    "pct0": lambda v: f"{v * 100:.0f}%",
    "pct1": lambda v: f"{v * 100:.1f}%",
    "dec1": lambda v: f"{v:.1f}",
    "dec2": lambda v: f"{v:.2f}",
    "dec3": lambda v: f"{v:.3f}",
    "g": lambda v: f"{v:g}",
    "str": str,
    "count": lambda v: f"{len(v):,}",
    "date": lambda v: _date(v, "%d %B %Y"),
    "daymonth": lambda v: _date(v, "%d %B"),
    "month": lambda v: _date(v, "%B %Y"),
    "all": lambda v: ", ".join(f"{x:g}" for x in v[:-1]) + f" and {v[-1]:g}",
    "all_but_first": lambda v: ", ".join(f"{x:g}" for x in v[1:-1]) + f" or {v[-1]:g}",
    "last": lambda v: f"{v[-1]:g}",
}

G, O, M = "benchmarks/gpqa_diamond", "benchmarks/otis_mock_aime", "benchmarks/math_level_5"

FACTS = {
    "author": ("byline/author", "str"), "written": ("byline/date", "date"),
    # data
    "n_bench": ("criteria/benchmarks", "int"),
    "gpqa": (f"{G}/name", "str"), "otis": (f"{O}/name", "str"), "math": (f"{M}/name", "str"),
    "gpqa_n": (f"{G}/n_questions", "int"), "otis_n": (f"{O}/n_questions", "int"), "math_n": (f"{M}/n_questions", "int"),
    "rows": ("data/analysis_rows", "int"), "retrieved": ("data/retrieved_at_utc", "date"),
    "gpqa_rows": (f"{G}/rows_modeled", "int"),
    "unver": ("data/rows_unverified", "int"), "dropped": ("data/dropped_from_model", "count"),
    "kmax": ("data/max_runs_searched", "int"),
    "exact": ("data/run_count_exact_share", "pct0"), "half": ("data/run_count_half_share", "pct0"),
    # criteria
    "crit": ("criteria/distinguishable_probability", "pct0"), "strict": ("criteria/strict_probability", "pct0"),
    "acc": ("criteria/gap_accuracy", "pct0"), "k8": ("criteria/runs_reference", "int"),
    "two_sided": ("criteria/two_sided_ratio", "dec2"),
    "rhos": ("criteria/correlations", "all"), "rhos_pos": ("criteria/correlations", "all_but_first"), "rho_hi": ("criteria/correlations", "last"),
    # ranking resolution
    "tied": (f"{G}/ranking/tied_for_first", "int"), "tied_strict": (f"{G}/ranking/tied_for_first_strict", "int"),
    "topn": ("gpqa_top_pairs/top_n", "int"), "top_pairs": ("gpqa_top_pairs/pairs", "int"),
    "top_ranked": ("gpqa_top_pairs/ranked", "int"), "top_max": ("gpqa_top_pairs/highest_probability", "pct0"),
    "top_range": (f"{G}/top15/score_range", "pts1"),
    # the top 15 published scores: their own accuracy, run count and the gap there
    "top_acc": (f"{G}/top15/median_score", "pct0"), "top_runs": (f"{G}/top15/median_runs", "int"), "top_k": (f"{G}/top15/rows_at_median_runs", "int"),
    "top_gap": (f"{G}/top15/gap_own", "pts1"), "raw_pairs": (f"{G}/top15/raw_pairs_clearing", "int"), "raw_n": (f"{G}/top15/raw_pairs", "int"),
    "tied_others": (f"{G}/ranking/not_distinguishable_from_leader", "int"),
    "sd_g_plain": (f"{G}/variance/run_sd_est", "pts0"),
    "adj_g": (f"{G}/adjacent/all/rho_0/distinguishable", "int"), "adj_g_n": (f"{G}/adjacent/all/rho_0/pairs", "int"),
    "adj_o": (f"{O}/adjacent/all/rho_0/distinguishable", "int"), "adj_o_n": (f"{O}/adjacent/all/rho_0/pairs", "int"),
    "adj_m": (f"{M}/adjacent/all/rho_0/distinguishable", "int"), "adj_m_n": (f"{M}/adjacent/all/rho_0/pairs", "int"),
    "a25": (f"{G}/adjacent/all/rho_0.25/distinguishable", "int"), "a50": (f"{G}/adjacent/all/rho_0.5/distinguishable", "int"),
    "a75": (f"{G}/adjacent/all/rho_0.75/distinguishable", "int"),
    "top_adj_75": (f"{G}/adjacent/top15/rho_0.75/distinguishable", "int"), "top_adj_n": (f"{G}/adjacent/top15/rho_0.75/pairs", "int"),
    # minimum detectable gap
    "gap_g": (f"{G}/gap_80pct_one_run/rho_0", "pts1"), "gap_o": (f"{O}/gap_80pct_one_run/rho_0", "pts1"), "gap_m": (f"{M}/gap_80pct_one_run/rho_0", "pts1"),
    "gap25": (f"{G}/gap_80pct_one_run/rho_0.25", "pts1"), "gap50": (f"{G}/gap_80pct_one_run/rho_0.5", "pts1"), "gap75": (f"{G}/gap_80pct_one_run/rho_0.75", "pts1"),
    "mult": ("paired_gain/rho_0.75/question_multiple", "dec1"),
    "rshare": ("gap_run_share_by_accuracy/0.8", "pct0"),
    # variance split: estimate and the lower bound that needs no run count
    "sd_g": (f"{G}/variance/run_sd_est", "pts2"), "sd_g_lb": (f"{G}/variance/run_sd_lower", "pts2"),
    "sd_o": (f"{O}/variance/run_sd_est", "pts2"), "sd_o_lb": (f"{O}/variance/run_sd_lower", "pts2"),
    "sd_m": (f"{M}/variance/run_sd_est", "pts2"), "sd_m_lb": (f"{M}/variance/run_sd_lower", "pts2"),
    "sh_g": (f"{G}/variance/run_share_est", "pct0"), "sh_g_lb": (f"{G}/variance/run_share_lower", "pct0"),
    "sh_o": (f"{O}/variance/run_share_est", "pct0"), "sh_o_lb": (f"{O}/variance/run_share_lower", "pct0"),
    "sh_m": (f"{M}/variance/run_share_est", "pct0"), "sh_m_lb": (f"{M}/variance/run_share_lower", "pct0"),
    "se_cut": (f"{G}/variance/se_reduction_8_runs", "pct0"),
    # single-run rows
    "single": ("single_run/single_run_rows", "int"), "go_rows": ("single_run/rows", "int"),
    "batch": ("single_run/batch_rows", "int"), "batch_old": ("single_run/batch_released_before_window", "int"),
    "d1": ("single_run/batch_first_start", "daymonth"), "d2": ("single_run/batch_last_start", "date"),
    "wstart": ("single_run/batch_window_start", "month"), "wend": ("single_run/batch_window_end", "month"),
    "since": ("single_run/rows_started_since_batch", "int"),
    # model and pooling
    "s_g": (f"{G}/shrinkage/median_abs_shift", "pts2"), "s_o": (f"{O}/shrinkage/median_abs_shift", "pts2"), "s_m": (f"{M}/shrinkage/median_abs_shift", "pts2"),
    "se_g": (f"{G}/median_published_stderr", "pts1"), "tau_pts": (f"{G}/tau_points_at_gap_accuracy", "pts1"),
    "tau": (f"{G}/hyper/tau/mean", "dec2"), "sfam": (f"{G}/hyper/sigma_family/mean", "dec2"), "slope": (f"{G}/trend_slope_logit_per_year", "dec2"),
    "cov_g": (f"{G}/shrinkage/median_share_of_distance_covered", "pct0"), "cov_m": (f"{M}/shrinkage/median_share_of_distance_covered", "pct0"),
    "lead": (f"{G}/shrinkage/top15_median_shift", "pts2abs"),
    "fam2": (f"{G}/families_with_2plus_versions", "int"), "fam": (f"{G}/families", "int"),
    "spl": ("largest_spline_lead_in_se", "dec1"),
    "robust": (f"{G}/robust_top15_max_change", "pts2"),
    "math_last": ("math_last_release", "month"),
    "n8rows": (f"{G}/n_eff_8_run_rows/rows", "int"), "neff25": (f"{G}/n_eff_8_run_rows/q25", "int"), "neff75": (f"{G}/n_eff_8_run_rows/q75", "int"),
    "answers": (f"{G}/answers_in_8_runs", "int"),
    "ties": (f"{O}/ranking/raw_ties_at_top_score", "int"),
    "c_miss": ("ceiling_example/correct_one_miss", "int"), "c_all": ("ceiling_example/answers", "int"), "c_neff": ("ceiling_example/n_eff_one_miss", "int"),
    # diagnostics and simulation
    "fits": ("diagnostics/fits", "int"), "rhat": ("diagnostics/max_rhat", "dec3"), "div": ("diagnostics/divergences", "int"),
    "cov": ("simulation/coverage", "pct1"), "ints": ("simulation/intervals", "int"), "reps": ("simulation/replicates_per_benchmark", "int"),
    "cov_single": ("simulation/coverage_single_run_rows", "pct1"), "cov_bound": ("simulation/coverage_boundary_rows", "pct1"),
    "cov_true": ("simulation/coverage_true_top15_rows", "pct0"),
    "cov_gq": ("simulation_estimated_top15/gpqa_diamond", "pct0"), "cov_o": ("simulation_estimated_top15/otis_mock_aime", "pct0"),
    "cov_mt": ("simulation_estimated_top15/math_level_5", "pct0"),
    "icalled": ("simulation/pairs_called_share_correct", "pct1"), "scalled": ("simulation/shared_questions/pairs_called_share_correct", "pct1"),
    "srho": ("simulation/shared_questions/rho", "g"), "sreps": ("simulation/shared_questions/replicates_per_benchmark", "int"),
    "scov": ("simulation/shared_questions/coverage", "pct1"),
    "slo": ("simulation/shared_questions/coverage_lowest_replicate", "pct0"), "shi": ("simulation/shared_questions/coverage_highest_replicate", "pct0"),
}

WRITEUP = """# How much of the gap between AI models on benchmarks is real?

*{author}, {written}*

Leaderboards rank AI models by benchmark score. How far apart must two scores be before their order means something? This analysis uses the scores and standard errors Epoch AI publishes for {n_bench} benchmarks it runs itself: {gpqa} ({gpqa_n} questions), {otis} ({otis_n}) and {math} ({math_n}): {rows} scores, one per model version per benchmark, retrieved on {retrieved}. No model was run and no question content was used.

## What the rankings can resolve

**Most of the top of the table is a tie.** On {gpqa}, {tied} of {gpqa_rows} model versions cannot be separated from the leader, the leader included: for each, the probability that the leader is truly better is below {crit} (Figure 4). Among the top {topn}, {top_ranked} of the {top_pairs} possible pairs can be ranked with {crit} confidence, and the highest probability is {top_max} (Figure 2). Of adjacent pairs, {adj_g} of {adj_g_n} can be told apart on {gpqa}, {adj_o} of {adj_o_n} on OTIS and {adj_m} of {adj_m_n} on {math}.

![Figure 4](figures/fig4_ranked_dots.png)

![Figure 2](figures/fig2_pairwise_heatmap.png)

**Small benchmarks cannot resolve small gaps.** The minimum detectable gap is the observed score gap at which the probability that the higher-scoring model is truly better reaches {crit}. In the general case, {acc} accuracy with one run per model, it is {gap_o} points on {otis_n} questions, {gap_g} on {gpqa_n} and {gap_m} on {math_n} (Figure 3). The top {topn} published scores on {gpqa} sit near {top_acc}, {top_k} of them with {top_runs} runs, and there the gap is {top_gap} points. They span {top_range} points, so the whole group is about one gap wide: on published scores alone, {raw_pairs} of its {raw_n} pairs clear that gap, narrowly, before the model's correction for the leaders.

![Figure 3](figures/fig3_min_detectable_gap.png)

## Where the noise comes from

A score is noisy for two reasons: a different sample of questions would change it, and so would a rerun on the same questions. Epoch publishes one score and one question-clustered standard error per model. With the run count, the two fix the average run-to-run variance within questions, so the sources can be separated for every model with more than one run. Run counts are inferred, so each estimate has a lower bound that needs no run count.

| Benchmark | Questions | Run-to-run SD of one run's score, points (lower bound) | Run-to-run share of one run's variance (lower bound) |
|---|---|---|---|
| {gpqa} | {gpqa_n} | {sd_g} ({sd_g_lb}) | {sh_g} ({sh_g_lb}) |
| OTIS | {otis_n} | {sd_o} ({sd_o_lb}) | {sh_o} ({sh_o_lb}) |
| {math} | {math_n} | {sd_m} ({sd_m_lb}) | {sh_m} ({sh_m_lb}) |

Averaging {k8} runs removes most of the run-to-run part and none of the question part, so it cuts the standard error of a {gpqa} score by only {se_cut}.

**{single} of {go_rows} rows on {gpqa} and OTIS have a single run**, so their run-to-run variance cannot be estimated. This is one batch, not a trend: {batch} were started between {d1} and {d2}, {batch_old} of those are models released before {wstart}, and all {since} rows started since {wend} have two or more runs or a perfect score on OTIS.

## The model, and why it changes little

The intervals come from a hierarchical model, fitted to each benchmark on the logit scale. Each version is partially pooled toward a linear release-date trend plus a model-family effect, a family being one underlying model at different reasoning settings. The likelihood is built from the published standard error, so repeated runs do not count as new questions.

Pooling changes little. The median estimate moves {s_g} points on {gpqa}, {s_m} on {math} and {s_o} on OTIS (Figure 1). The reason is that a published score is already precise compared with how much versions differ: on {gpqa} the median standard error is {se_g} points, while versions scatter around trend and family with a standard deviation of about {tau_pts} points at {acc} accuracy. So the estimate closes only {cov_g} of the distance to its pooling target at the median, and the ranking barely changes. What the model adds is the intervals, the pairwise probabilities, and a downward correction for the leaders, whose high scores are partly luck: {lead} points at the median of the {gpqa} top {topn}.

![Figure 1](figures/fig1_raw_vs_shrunken.png)

All {fits} fits converged (largest R-hat {rhat}, {div} divergent transitions). In a simulation that rebuilds a score and standard error from simulated question-level results, the {crit} intervals covered the true value {cov} of the time.

## Shared questions make these results conservative

Every model answers the same questions, so two models' question-sampling errors are positively correlated and partly cancel in a comparison. The published data cannot show how strongly. The results above treat models as independent, the conservative case: it understates how often the higher-ranked model is truly better. As an approximate sensitivity check, assumed correlations of {rhos} between two models' per-question success rates give minimum detectable gaps of {gap_g}, {gap25}, {gap50} and {gap75} points at {gpqa_n} questions, and {adj_g}, {a25}, {a50} and {a75} adjacent pairs told apart on {gpqa}. The change is modest because run-to-run noise is independent across models and does not cancel.

## What would do better

Per-question results: which questions each model answered correctly, not their content. Two models could then be compared question by question, and the correlation measured instead of assumed. If it were {rho_hi}, the gap needed at {gpqa_n} questions would fall from {gap_g} to {gap75} points, which under independence would take {mult} times as many questions. Every evaluation already produces these results, so the gain needs no new runs. It would not remove run-to-run noise, and the true correlation may be lower.

## Limitations

- **Run counts are inferred.** The smallest run count consistent with a score and its standard error equals the true count in about {exact} of simulated rows and half of it in about {half}. Only the variance split uses run counts, hence its lower bounds.
- **The top of OTIS is at the ceiling.** {ties} versions have a perfect score and enter the model as {otis_n} of {otis_n} correct, so their order is not informative. In simulation the {crit} intervals for the OTIS top {topn} covered the true value {cov_o} of the time, against {cov_gq} on {gpqa} and {cov_mt} on {math}. No conclusion here rests on the top of OTIS.
- **The simulation draws true accuracies from the fitted model**, the favorable case. It tests the likelihood, not the trend or family structure.
- **Data gaps.** {math} has no model released after {math_last}. The model omits {dropped} rows without a release date. The variance split omits {unver} rows with irregular scores.
- **The minimum detectable gap** uses a normal approximation. Requiring a {crit} interval for the true gap to exclude zero multiplies every gap by {two_sided}.
- **Scope.** These are one evaluator's runs under its own settings. Nothing here shows that any model or lab is ahead.

Data: Epoch AI Benchmarking Hub, CC BY. Method details: `model_diagnostics.md`.
"""

NOTES = """# Explainer notes

For TW. Plain-language notes on the parts of the method that need explaining, then the questions a skeptical statistician is most likely to ask. Generated by `src/writeup.py` from `reports/results.json`, so the numbers match the write-up.

## The effective sample size likelihood

Epoch publishes one score and one standard error per model. The standard error is computed across questions after each question is averaged over its runs, so it already knows that {k8} runs of {gpqa_n} questions are not {answers} independent answers. A binomial likelihood needs a number of trials, so I ask how many independent questions would give this standard error at this score: `n_eff = p(1 - p) / se^2`. For a model run once that is exactly the number of questions. For the {n8rows} {gpqa} rows with {k8} runs it is typically {neff25} to {neff75}. The model treats the score as `score * n_eff` successes in `n_eff` trials, which matches the mean and variance of the score and nothing else. Its weak spot is the ceiling, where the standard error rests on one or two missed questions. On OTIS, {k8} runs with a single wrong answer ({c_miss} of {c_all}) imply {c_neff} effective questions, while a perfect score has a standard error of zero and is entered as {otis_n} questions by rule.

## The run-count recovery

Epoch does not publish how many times each model was run. With n questions marked right or wrong and K runs, only certain pairs of score and standard error are possible, because both are built from whole-number counts of correct runs per question. For each row I take the smallest K up to {kmax} that fits the published pair exactly. The true K is that number or a multiple of it: in simulation the smallest fit is the true count in about {exact} of rows and half of it in about {half}. The ranking model never uses K. The variance split does, through a factor of `K / (K - 1)`, so a K that is too small overstates run-to-run variance. That is why every variance estimate sits next to a lower bound that needs no K. The bound is `p(1 - p) - (n - 1) se^2`, which equals the average of `p_i (1 - p_i)` over questions exactly and can only understate the run-to-run variance. Rows with one run carry no run-to-run information ({single} of {go_rows} on {gpqa} and OTIS), and perfect scores and the {unver} rows with irregular scores cannot be checked.

## The trend and family pooling

Partial pooling needs a target. One benchmark mean would pull a new model toward the average of every model since the benchmark began, which is wrong in a known direction. So each version is pooled toward a straight line in release date on the logit scale ({slope} logits per year on {gpqa}) plus an effect for its family. Family is Epoch's `model_group`, which mostly ties together one model at different reasoning settings. How hard the model pulls depends on how noisy a score is next to how much versions really differ. On {gpqa} the version standard deviation is {tau} logits ({tau_pts} points at {acc} accuracy) and the family standard deviation is {sfam}, against a median standard error of {se_g} points. So the pull is weak: the median estimate closes {cov_g} of the distance to its target on {gpqa} and {cov_m} on {math}. A spline trend was at most {spl} standard errors better in leave-one-out cross-validation, so the line stayed. The weak spot is that only {fam2} of {fam} {gpqa} families have more than one version, and for the rest the family and version effects are separated only by the prior.

## The correlation sensitivity

All models sit the same exam. A question that is hard for one model tends to be hard for the others, so two scores rise and fall together when the question set changes, and that shared part cancels in their difference. I cannot measure it without per-question results, so the main results ignore it, which errs toward calling real differences noise. The sensitivity analysis asks what happens if the correlation between two models' per-question success rates were {rhos_pos}. The correlation is applied only to the question-sampling part of the variance, because a rerun of one model is independent of a rerun of another. For the minimum detectable gap that is a formula. For the rankings it is a refit with each row's effective sample size raised to match, which is right for two models with similar scores and makes single-model intervals too narrow, so only pairwise results are read from those fits. At a correlation of {rho_hi} the gap at {gpqa_n} questions falls from {gap_g} to {gap75} points, and adjacent pairs told apart on {gpqa} go from {adj_g} to {a75} of {adj_g_n}. The effect is modest because {rshare} of one run's variance near {acc} accuracy is run-to-run noise, which does not cancel.

## The simulation check

To test whether a {crit} interval holds the truth {crit} of the time, I need data where the truth is known. Each replicate draws true accuracies from the fitted model, using the real release dates, families, question counts and run counts. It then draws a success probability for every question, simulates each run as right or wrong answers, and reduces the result to what Epoch publishes: a score and a clustered standard error. The same model code is fitted and the intervals are compared with the truth. Over {reps} replicates per benchmark, {cov} of {ints} intervals held the truth. A second scenario, with {sreps} replicates per benchmark, makes models find the same questions hard (correlation {srho}). Average coverage stays at {scov}, but single replicates range from {slo} to {shi}, because the intervals can all miss in the same direction. The real data is one such replicate. The check also found a defect: for the {topn} versions ranked highest, coverage is {cov_gq} on {gpqa}, {cov_mt} on {math} and {cov_o} on OTIS.

## Questions a skeptical statistician would ask

**You turned a score and a standard error into a binomial count. Is that likelihood trustworthy, especially near a perfect score?**

Over most of the table yes, near the ceiling no. It matches two moments only. In simulation, coverage is {cov} overall, {cov_single} for single-run rows and {cov_bound} for rows with a perfect or zero score. It is {cov_o} for the OTIS top {topn}. The likely cause is the noisy standard error near the ceiling described above. I have not tested that explanation, and I have not applied the usual remedy, which is to smooth the standard errors with a variance function. The honest position is that the top of OTIS should not be read, and the write-up does not read it.

**The models answered the same questions and you treated their errors as independent. Are the pairwise probabilities wrong?**

They are biased toward a coin flip, in a known direction. A claim that two models cannot be separated is therefore conservative, and a paired analysis would separate some pairs that this one cannot. I cannot say how many, because the correlation cannot be estimated from the published data. Across the sensitivity range the count of adjacent pairs told apart on {gpqa} moves from {adj_g} to {a75} of {adj_g_n}, and in the top {topn} it stays at {top_adj_75} of {top_adj_n}. In the shared-difficulty simulation, pairs called at {crit} were ordered correctly {scalled} of the time, against {icalled} with independent questions, which is the expected direction. The sensitivity is an approximation, and the true correlation could be above {rho_hi}.

**The simulation draws the truth from your own fitted model. Is the coverage result circular?**

Partly. It checks the likelihood approximation, the handling of single-run and ceiling rows, and the sampler. It does not check that a linear trend with normal family and version effects describes real models. The evidence on that is indirect: a Student-t version of the model moved the {gpqa} top {topn} by at most {robust} points, and the spline was not clearly better. Coverage for the {topn} truly best versions on each benchmark is {cov_true}, below {crit}, because pooling pulls the best versions down. The tie count also depends on the threshold: {tied} versions on {gpqa} cannot be separated from the leader at {crit}, and {tied_strict} at {strict}.
"""

PLAIN = """# Which AI model is best? Often the test cannot say

*{author}, {written}*

AI models are compared by giving them the same test and ranking the scores. One widely used test, {gpqa}, has {gpqa_n} hard science questions. The chart shows the top of the ranking for {gpqa_rows} model versions tested by Epoch AI, a research organization.

![Figure 4](figures/fig4_ranked_dots.png)

Each dot is the best estimate of the share of questions a model gets right. Each bar shows where its true score probably lies. The bars are wide, and they overlap.

**The top {tied} are too close to call.** One model is first on paper. For each of the next {tied_others}, also in blue, the chance that the leader is really the better model is below {crit}. With different questions, the order among them could easily change. Only the gray models are probably behind.

Scores are uncertain for two reasons. First, a test is a sample: {gpqa_n} questions are a small slice of what a model could be asked, and a model can be lucky in the ones it gets. Second, these models do not answer the same way every time. Repeat the test and a typical model's score moves by about {sd_g_plain} points.

Among these top models, two scores need to be about {top_gap} points apart before the higher one is {crit} likely to belong to the better model. The top {topn} scores sit within {top_range} points. Shorter tests need bigger gaps: for a model that gets {acc} right and is tested once, about {gap_o} points on a test of {otis_n} questions, against {gap_m} on a test of {math_n}.

So when a new model takes first place by a point, on a test this size, read it as a tie. A lead means more when the gap is large or the test is long.

Data: Epoch AI, CC BY. Full analysis: writeup.md.
"""

DOCUMENTS = {"writeup.md": WRITEUP, "writeup_plain.md": PLAIN, "explainer_notes.md": NOTES}


def resolve(res: dict, path: str):
    node = res
    for key in path.split("/"):
        node = node[key]
    return node


def source(path: str) -> str:
    return f"src/writeup.py: BYLINE/{path.split('/', 1)[1]}" if path.startswith("byline/") else f"reports/results.json: {path}"


class Bound(dict):
    """format_map source that resolves a placeholder from results.json (or BYLINE) and records the use."""

    def __init__(self, res: dict):
        super().__init__()
        self.res, self.used = {**res, "byline": BYLINE}, {}

    def __missing__(self, name: str) -> str:
        path, fmt = FACTS[name]
        text = FORMATS[fmt](resolve(self.res, path))
        self.used[name] = {"placeholder": name, "text": text, "source": source(path), "format": fmt}
        return text


def render(template: str, res: dict) -> tuple[str, list[dict]]:
    bound = Bound(res)
    return template.format_map(bound), list(bound.used.values())


def main() -> None:
    res = json.loads((REPORTS / "results.json").read_text())
    trace = []
    for name, template in DOCUMENTS.items():
        text, used = render(template, res)
        (REPORTS / name).write_text(text)
        trace += [{"document": f"reports/{name}", **u} for u in used]
        print(f"wrote reports/{name}: {len(text.split()):,} words, {len(used)} numbers and names from results.json")
    with TRACE.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["document", "placeholder", "text", "source", "format"], lineterminator="\n")
        w.writeheader()
        w.writerows(trace)


if __name__ == "__main__":
    main()
