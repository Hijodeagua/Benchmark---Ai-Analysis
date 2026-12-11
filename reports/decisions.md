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
34. **Figure colors come from one documented palette**: one blue for estimates, gray for de-emphasis, a single-hue ramp for ordered series. The two ordered ramps were checked with a palette validator for lightness steps and contrast. Rejected: coloring by lab, which would invite a comparison between labs that the intervals do not support.
35. **The single-run finding is written as the data shows it.** TW asked for a finding that evaluation shifted to single runs in the second half of 2026, so that run-to-run variance cannot be estimated for most recent models. The 167 rows are one batch from July and August 2026, mostly older models, and no row started since September 2026 has a single run. The audit sentence that suggested a shift was mine and is corrected. Rejected: writing the finding as worded. TW confirmed.

## Phase 3

36. **The write-up leads with what the rankings can resolve, and treats the model as method.** TW's direction. Rejected: leading with the hierarchical model, which changes the estimates very little.
37. **The minimum detectable gap is defined as the observed score gap at which the probability that the higher-scoring model is truly better reaches 0.90.** TW's correction. The same sentence is in figure 3, the write-up and the diagnostics, and a test checks that. Rejected: "smallest true gap", which describes a power calculation that was not done.
38. **The write-up and the explainer notes are templates filled in from `reports/results.json`.** A test fails if a template contains a typed digit, if a file on disk is not what its template renders to, or if `results.json` is not what the tables give. Rejected: hand-written markdown with a test that searches the tables for each number, which passes on coincidental matches.
39. **The word limit is counted over the whole file**, with the table, headings and image lines included. Rejected: counting prose only, which would allow a longer document.
40. **The OTIS defaults stay.** TW's decision. Ceiling rows enter as 45 of 45 and the standard errors are not smoothed. Figure 1 carries a caveat under the OTIS panel and the write-up draws no conclusion from the top of OTIS. Rejected: assuming 8 runs for the ceiling rows, and adding a variance-function smoothing step.
41. **Figure 4 states its color rule in one line above the plot.** Neighboring blue and gray bars overlap almost completely, because the rule compares each model with the leader and not with its neighbor. Rejected: a divider line between the two groups, which would suggest a gap in the scores.
42. **The fresh-clone check clones from GitHub, not from the working directory.** It runs `make all` with a new virtual environment and requires the write-up, the notes, `results.json` and the eight figure files to come out byte for byte as committed. Rejected: cloning the local directory, which is not what a reader gets.
43. **The headline numbers on the progress page are the ranking results**: versions tied for first, pairs in the top 15 that can be ranked, and the minimum detectable gap by benchmark size. Rejected: keeping the run-to-run share there. It is in the write-up.
44. **No model or lab is named in the write-up text.** Model names appear only as row labels in the figures. Rejected: naming the leader, which reads as a claim the intervals do not support.

## Phase 4

45. **Refinement 11, the cross-benchmark model, is skipped.** TW's decision.
46. **The gap for the GPQA Diamond top 15 is computed at their own accuracy, run count and run-to-run share**, and checked against their published standard errors, which give the same figure to 0.1 point. Their own run-to-run share is 14% (12% as the lower bound). Rejected: the share used for the general curves near that accuracy (36%, taken over all three benchmarks). It does not hold for these rows and would understate their gap by about 0.3 points.
47. **"Top 15" in that comparison means the 15 highest published scores**, the list a leaderboard reader sees. The 2 pairs that clear the gap on published scores are also in the model's top 15, where no pair reaches 0.90, and the build stops if that changes. Rejected: restating the comparison for the model's top 15, which differs by two versions.
48. **To stay within 1,200 words the write-up lost four things**: the sentence on how many ranks down a version must look to find one it can be told apart from, the limitation on family effects, the note that the gap gives both models the same accuracy, and the pointer to the trace table. All four remain in `reports/model_diagnostics.md` or the README. Rejected: cutting the adjacent-pair counts or the lower bounds.
49. **The plain write-up rounds the run-to-run figure to whole points.** At that rounding the estimate and the lower bound that needs no run count are the same number, and a test checks it. "About 300 words" is tested as 270 to 330. Rejected: quoting an estimate and a bound to readers with no statistics background.
50. **The byline date is fixed in `src/writeup.py`**, not taken from the clock. Rejected: stamping the build date, which would make a rebuild on a later day differ from the committed files and fail the fresh-clone check.
51. **The progress page lists the refinements in their own section**, with refinement 11 shown as skipped. Rejected: adding them to the ten hard requirements.
52. **American spelling throughout**, on TW's instruction: reports, figure text, README, progress page, and the code and result keys behind them. `tests/test_spelling.py` checks a fixed list of British forms, reads figure text from the SVG files, and reads only column names and keys from the tables and `results.json`, whose rows hold model names from the data. Dates stay in day-month-year order, which is not a spelling matter. Rejected: a general spell-checker, which would add a dependency and flag model names and code.
