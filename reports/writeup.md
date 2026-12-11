# How much of the gap between AI models on benchmarks is real?

Leaderboards rank AI models by benchmark score. How far apart must two scores be before their order means something? This analysis uses the scores and standard errors Epoch AI publishes for 3 benchmarks it runs itself: GPQA Diamond (198 questions), OTIS Mock AIME 2024-2025 (45) and MATH Level 5 (1,324): 788 scores, one per model version per benchmark, retrieved on 11 December 2026. No model was run and no question content was used.

## What the rankings can resolve

**Most of the top of the table is a tie.** On GPQA Diamond, 17 of 349 model versions cannot be separated from the leader, the leader included: for each, the probability that the leader is truly better is below 90% (Figure 4). Among the top 15, 0 of the 105 possible pairs can be ranked with 90% confidence, and the highest probability is 89% (Figure 2). A typical version must look 26 places down the table, 4.5 points away, to find one it can be told apart from. Of adjacent pairs, 2 of 348 can be told apart on GPQA Diamond, 0 of 326 on OTIS and 17 of 107 on MATH Level 5.

![Figure 4](figures/fig4_ranked_dots.png)

![Figure 2](figures/fig2_pairwise_heatmap.png)

**Small benchmarks cannot resolve small gaps.** The minimum detectable gap is the observed score gap at which the probability that the higher-scoring model is truly better reaches 90%. At 80% accuracy with one run per model it is 10.8 points on 45 questions, 5.2 on 198 and 2.0 on 1,324 (Figure 3). The top 15 published scores on GPQA Diamond span 2.5 points.

![Figure 3](figures/fig3_min_detectable_gap.png)

## Where the noise comes from

A score is noisy for two reasons: a different sample of questions would change it, and so would a rerun on the same questions. Epoch publishes one score and one question-clustered standard error per model. With the run count, the two fix the average run-to-run variance within questions, so the sources can be separated for every model with more than one run. Run counts are inferred, so each estimate has a lower bound that needs no run count.

| Benchmark | Questions | Run-to-run SD of one run's score, points (lower bound) | Run-to-run share of one run's variance (lower bound) |
|---|---|---|---|
| GPQA Diamond | 198 | 2.00 (1.87) | 40% (35%) |
| OTIS | 45 | 2.98 (2.71) | 49% (42%) |
| MATH Level 5 | 1,324 | 0.77 (0.67) | 44% (36%) |

Averaging 8 runs removes most of the run-to-run part and none of the question part, so it cuts the standard error of a GPQA Diamond score by only 20%.

**217 of 680 rows on GPQA Diamond and OTIS have a single run**, so their run-to-run variance cannot be estimated. This is one batch, not a trend: 167 were started between 11 July and 28 August 2026, 133 of those are models released before July 2026, and all 81 rows started since September 2026 have two or more runs or a perfect score on OTIS.

## The model, and why it changes little

The intervals come from a hierarchical model, fitted to each benchmark on the logit scale. Each version is partially pooled toward a linear release-date trend plus a model-family effect, a family being one underlying model at different reasoning settings. The likelihood is built from the published standard error, so repeated runs do not count as new questions.

Pooling changes little. The median estimate moves 0.36 points on GPQA Diamond, 0.03 on MATH Level 5 and 0.69 on OTIS (Figure 1). The reason is that a published score is already precise compared with how much versions differ: on GPQA Diamond the median standard error is 2.4 points, while versions scatter around trend and family with a standard deviation of about 6.3 points at 80% accuracy. So the estimate closes only 14% of the distance to its pooling target at the median, and the ranking barely changes. What the model adds is the intervals, the pairwise probabilities, and a downward correction for the leaders, whose high scores are partly luck: 0.69 points at the median of the GPQA Diamond top 15.

![Figure 1](figures/fig1_raw_vs_shrunken.png)

All 21 fits converged (largest R-hat 1.006, 0 divergent transitions). In a simulation that rebuilds a score and standard error from simulated question-level results, the 90% intervals covered the true value 89.1% of the time.

## Shared questions make these results conservative

Every model answers the same questions, so two models' question-sampling errors are positively correlated and partly cancel in a comparison. The published data cannot show how strongly. The results above treat models as independent, the conservative case: it understates how often the higher-ranked model is truly better. As an approximate sensitivity check, assumed correlations of 0, 0.25, 0.5 and 0.75 between two models' per-question success rates give minimum detectable gaps of 5.2, 4.7, 4.2 and 3.7 points at 198 questions, and 2, 3, 4 and 5 adjacent pairs told apart on GPQA Diamond. The change is modest because run-to-run noise is independent across models and does not cancel.

## What would do better

Per-question results: which questions each model answered correctly, not their content. Two models could then be compared question by question, and the correlation measured instead of assumed. If it were 0.75, the gap needed at 198 questions would fall from 5.2 to 3.7 points, which under independence would take 1.9 times as many questions. Every evaluation already produces these results, so the gain needs no new runs. It would not remove run-to-run noise, and the true correlation may be lower.

## Limitations

- **Run counts are inferred.** The smallest run count consistent with a score and its standard error equals the true count in about 88% of simulated rows and half of it in about 12%. Only the variance split uses run counts, hence its lower bounds.
- **The top of OTIS is at the ceiling.** 20 versions have a perfect score and enter the model as 45 of 45 correct, so their order is not informative. In simulation the 90% intervals for the OTIS top 15 covered the true value 75% of the time, against 89% on GPQA Diamond and 88% on MATH Level 5. No conclusion here rests on the top of OTIS.
- **The simulation draws true accuracies from the fitted model**, the favourable case. It tests the likelihood, not the trend or family structure.
- **Family effects lean on the prior.** Only 66 of 239 GPQA Diamond families have more than one version.
- **Data gaps.** MATH Level 5 has no model released after October 2025. 4 rows without a release date are left out of the model and 30 rows with irregular scores out of the variance split.
- **The minimum detectable gap** uses a normal approximation and the same accuracy for both models. Requiring a 90% interval for the true gap to exclude zero multiplies every gap by 1.28.
- **Scope.** These are one evaluator's runs under its own settings. Nothing here shows that any model or lab is ahead.

Data: Epoch AI Benchmarking Hub, CC BY. Method details: `model_diagnostics.md`. Number sources: `tables/writeup_numbers.csv`.
