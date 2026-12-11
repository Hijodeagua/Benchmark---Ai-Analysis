# Decisions

Routine choices, each with the alternative that was rejected. Newest at the bottom.

## Phase 1

1. **Commit the raw ZIP and run from that snapshot.** `make all` verifies it against `data/raw/manifest.json`; `make refresh` pulls a new one. Rejected: download on every run. Epoch replaces the ZIP daily, so the numbers in the reports would drift.
2. **Use the ZIP, not the `epochai` Python client.** Rejected: the client. It reads Airtable and needs an API key.
3. **Score column is `Best score (across scorers)`.** Epoch's `benchmark_metadata.csv` names it as the score column. Rejected: `mean_score`. The two differ in 6 rows.
4. **One row is one model version, including its reasoning setting.** Rejected: collapsing to one row per model family. That needs a hand-built mapping, and picking the best setting per family biases scores upward.
5. **Infer question counts and run counts from the score and standard error.** Neither is a column. Rejected: trusting the site's statement of 16 runs. It holds for a minority of rows.
6. **Treat the inferred run count as a lower bound.** A smaller K than the true one also fits in about 1 row in 8. Rejected: reporting it as exact, which my first draft did until a simulation test showed otherwise.
7. **Three benchmarks: GPQA Diamond, OTIS Mock AIME 2024-2025, MATH Level 5.** Rejected: adding Furniture Assembly as a fourth. It has at most 2 runs per model and 48 models.
8. **Do not download Epoch's Inspect logs.** They hold per-question results but also question text and transcripts, and Epoch gates its log viewer against automated access. Rejected: using them for a bootstrap over questions.
9. **Keep unverified rows in the ranking, leave them out of the variance split.** This is the default pending TW's answer. Rejected for now: dropping all 30, which removes models from the top of the GPQA Diamond table.
10. **NumPyro for the hierarchical model.** Rejected: PyMC. The simulation check refits the model many times and NumPyro's compiled sampler is faster for that.
11. **`status.json` records HEAD at the time it was generated.** That is the parent of the commit that contains the file. Rejected: a second commit just to stamp the hash, because the brief wants status updated in the same commit as the work.
12. **Statuses are computed from files and test results; open questions are the only hand-written input** (`docs/open_questions.json`). Rejected: a hand-kept checklist.
13. **README counts as done only when `make all` covers every stage.** Rejected: marking it done now, when the later stages do not exist yet.
14. **The browser check for the progress page is a Node script outside `make all`.** Rejected: Python Playwright inside the pipeline. It would add a browser download to every reproduction.
15. **Pinned with a full lock file** (`requirements.txt`, generated from `requirements.in`). Rejected: pinning only top-level packages.

## Phase 2

16. **Keep the 30 unverified rows in the ranking, leave them out of the variance split.** TW's decision. Rejected: dropping them.
17. **Pool toward a release-date trend plus a model-family effect.** TW's direction. Family is `model_group` in Epoch's `model_metadata.csv`, which matches every row. Rejected: one benchmark mean (the original plan), and parsing families out of version names by hand.
18. **Linear trend on the logit scale.** Compared with a cubic spline by PSIS-LOO. The rule was written into `model.choose_trend` before the choice: spline only if it is better by more than 2 standard errors of the difference on some benchmark and not worse by that margin on any. No benchmark met it. Numbers are in `reports/model_diagnostics.md`, section 4. Rejected: the spline, and choosing a different trend per benchmark, which adds a forking path for no clear gain.
19. **The likelihood uses an effective sample size taken from the published standard error.** Rejected: a binomial with questions times runs as the number of trials. Repeated runs on the same questions are not new questions, and that likelihood would make every interval too narrow.
20. **Rows at 100% or 0% enter as n of n questions.** Their standard error is 0, so the run count cannot be recovered. Rejected: assuming 8 runs because that was the norm when they were run. That imputes a run count. The cost of the conservative choice is described in the diagnostics, section 11.
21. **Drop the 4 rows with no release date from the ranking model.** They have no position on the trend. They are listed in the audit and in `reports/tables/model_dropped_rows.csv`. Rejected: imputing a date.
22. **"Told apart at 90%" means the probability that A is truly better than B is at least 0.90.** Rejected as the main definition: a 90% interval for the difference that excludes zero, which is the same as a probability of 0.95. The minimum detectable gap is reported both ways.
23. **Correlation between models' question-level results is a sensitivity analysis, not a parameter.** It cannot be estimated without per-question results. The assumed correlation applies to the question-sampling part of the variance only. Run-to-run noise is independent across models. Rejected: a joint model with shared question effects, which the published data cannot support.
24. **Centered parameterization with weakly informative priors.** Every row has enough data for the centered form to sample cleanly. Rejected: a reparameterization by total SD and family share. I tried it and the gain in effective sample size was small.
25. **Student-t version effects are a robustness refit, not the main model.** Rejected: making it the main model. It changes the top 15 estimates by under 0.2 points and is harder to explain.
26. **No chance floor in the link.** Rejected: a link with a 25% floor for GPQA Diamond, which is four-option multiple choice. It matters near the floor, and the questions here are about the top of the table.
27. **The simulation generates question-level outcomes and reduces them to a score and standard error, as Epoch does.** Truths come from the fitted hierarchy. Rejected: simulating straight from the model's own likelihood, which would only test the sampler.
28. **The simulation uses shorter chains than the main fits** (500 warmup and 500 draws per chain against 1,500 and 4,000). Rejected: full-length chains for 180 fits, which would put `make all` at several hours.
29. **`make all` reruns the simulation every time** (about 9 of its 16 minutes). Rejected: committing the simulation output and skipping the rerun. Verification check 1 asks that a fresh clone regenerate every number.
30. **Verification check 4 tests against the pooling target, not a benchmark mean.** With a trend and family term there is no single mean to shrink toward. "More runs shrink less" is tested with synthetic twin rows that differ only in run count, and by a rank correlation on the real fits. Rejected: keeping the original wording, which the new model is not meant to satisfy.
31. **The minimum detectable gap uses the run-to-run share of rows near each accuracy level.** The share falls as scores rise. Rejected: one pooled share for all accuracy levels.
32. **Figures 2 and 4 use GPQA Diamond.** Rejected: OTIS Mock AIME, whose top is at the ceiling, and MATH Level 5, which has no model after 2025.
33. **Figure 1 shows the top 15 per benchmark on one shared axis.** Rejected: all rows. More than 300 intervals per panel cannot be read. The shift statistics for all rows are printed in each panel.
34. **Figure colours come from one documented palette**: one blue for estimates, grey for de-emphasis, a single-hue ramp for ordered series. The two ordered ramps were checked with a palette validator for lightness steps and contrast. Rejected: colouring by lab, which would invite a comparison between labs that the intervals do not support.
35. **The single-run finding is written as the data shows it.** TW asked for a finding that evaluation shifted to single runs in the second half of 2026, so that run-to-run variance cannot be estimated for most recent models. The 167 rows are one batch from July and August 2026, mostly older models, and no row started since September 2026 has a single run. The audit sentence that suggested a shift was mine and is corrected. Rejected: writing the finding as worded. Flagged for TW.
