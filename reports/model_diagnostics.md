# Model diagnostics

Written by `src/summarize.py` from `reports/tables/` and `reports/verification/`. Regenerate with `make all`.

## 1. Verdict

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Largest R-hat, all parameters, all fits | 1.0059 | below 1.01 | pass |
| Divergent transitions, all fits | 0 | 0 | pass |
| Smallest bulk ESS / tail ESS | 695 / 524 | reported, no threshold set |  |
| Coverage of 90% intervals in simulation | 0.891 | 0.90 plus or minus 0.03 | pass |

21 fits in total: 3 main fits, 6 for the trend comparison, 9 for the correlation sensitivity and 3 for the Student-t check. The thresholds apply to these. The simulation ran 180 further, shorter fits; 1 of them had divergent transitions, 23 in 360,000 draws (section 9).

## 2. The model

One model per benchmark. For model version m, released at time t_m, in family g(m):

```
theta_m   ~ Normal(b0 + b1 * t_m + family_g(m), tau)       logit of true accuracy
family_g  ~ Normal(0, sigma_family)
s_m       ~ quasi-Binomial(n_eff_m, inv_logit(theta_m))    s_m = score_m * n_eff_m
b0, b1    ~ Normal(0, 5)
tau, sigma_family ~ HalfNormal(2)
```

- **Likelihood.** `n_eff` is the binomial sample size whose variance equals the published standard error. Epoch's standard error is clustered by question, so the 138 GPQA Diamond rows with 8 runs count as 266 to 321 effective questions (middle half of rows, median 282), not 1,584. A single-run row gets exactly the number of questions. The term enters the log density as `s log p + (n_eff - s) log(1 - p)` with non-integer counts.
- **Rows at 100% or 0%.** Their published standard error is 0, so the run count cannot be recovered. They enter as n of n questions (one run's worth of evidence). This is the conservative choice and it has a visible side effect on OTIS, described in section 11.
- **Rows with irregular scores.** The 30 rows whose run count could not be checked enter with their published standard error like every other row. They are left out of the variance decomposition only.
- **Pooling.** Estimates are pulled toward a release-date trend plus a family effect, not toward one benchmark mean. Family is `model_group` from Epoch's `model_metadata.csv`, which matched every row. It groups the same underlying model at different reasoning settings.
- **Sampler.** NUTS in NumPyro, 4 chains, 1,500 warmup and 4,000 retained draws per chain, target acceptance 0.9, centered parameterization, chains started at the smoothed empirical logits. The simulation fits use 500 warmup and 500 draws per chain.

Rows and families:

| benchmark | questions | rows in data | rows modelled | families | families with 2+ versions | versions in those families |
|---|---|---|---|---|---|---|
| GPQA Diamond | 198 | 351 | 349 | 239 | 66 | 176 |
| OTIS Mock AIME 2024-2025 | 45 | 329 | 327 | 223 | 59 | 163 |
| MATH Level 5 | 1324 | 108 | 108 | 94 | 12 | 26 |

Rows left out of the model because they have no release date, so no place on the trend:

| benchmark | model_version | reason |
|---|---|---|
| GPQA Diamond | glm-4.7-flash_none | no release date |
| GPQA Diamond | glm-4.7-flash | no release date |
| OTIS Mock AIME 2024-2025 | glm-4.7-flash | no release date |
| OTIS Mock AIME 2024-2025 | glm-4.7-flash_none | no release date |

## 3. Convergence, fit by fit

| benchmark | fit | divergences | max R-hat | min bulk ESS | min tail ESS | parameters |
|---|---|---|---|---|---|---|
| GPQA Diamond | trend comparison, linear, no family term | 0 | 1.0023 | 23907 | 9975 | 352 |
| GPQA Diamond | trend comparison, spline, no family term | 0 | 1.0013 | 7219 | 9646 | 357 |
| OTIS Mock AIME 2024-2025 | trend comparison, linear, no family term | 0 | 1.0015 | 16307 | 9252 | 330 |
| OTIS Mock AIME 2024-2025 | trend comparison, spline, no family term | 0 | 1.0014 | 6277 | 9125 | 335 |
| MATH Level 5 | trend comparison, linear, no family term | 0 | 1.0019 | 34898 | 10188 | 111 |
| MATH Level 5 | trend comparison, spline, no family term | 0 | 1.0014 | 12622 | 10049 | 116 |
| GPQA Diamond | main | 0 | 1.0015 | 3103 | 5292 | 592 |
| GPQA Diamond | sensitivity, rho = 0.25 | 0 | 1.0019 | 2815 | 4774 | 592 |
| GPQA Diamond | sensitivity, rho = 0.5 | 0 | 1.0017 | 3128 | 5106 | 592 |
| GPQA Diamond | sensitivity, rho = 0.75 | 0 | 1.0020 | 2699 | 4504 | 592 |
| GPQA Diamond | robustness, Student-t version effects | 0 | 1.0014 | 3884 | 3937 | 592 |
| OTIS Mock AIME 2024-2025 | main | 0 | 1.0019 | 1748 | 2106 | 554 |
| OTIS Mock AIME 2024-2025 | sensitivity, rho = 0.25 | 0 | 1.0023 | 1708 | 2021 | 554 |
| OTIS Mock AIME 2024-2025 | sensitivity, rho = 0.5 | 0 | 1.0022 | 1649 | 2324 | 554 |
| OTIS Mock AIME 2024-2025 | sensitivity, rho = 0.75 | 0 | 1.0021 | 1738 | 2057 | 554 |
| OTIS Mock AIME 2024-2025 | robustness, Student-t version effects | 0 | 1.0017 | 2147 | 2910 | 554 |
| MATH Level 5 | main | 0 | 1.0012 | 1988 | 2897 | 206 |
| MATH Level 5 | sensitivity, rho = 0.25 | 0 | 1.0059 | 695 | 524 | 206 |
| MATH Level 5 | sensitivity, rho = 0.5 | 0 | 1.0015 | 2058 | 2767 | 206 |
| MATH Level 5 | sensitivity, rho = 0.75 | 0 | 1.0018 | 1751 | 2525 | 206 |
| MATH Level 5 | robustness, Student-t version effects | 0 | 1.0014 | 1518 | 2756 | 206 |

The lowest tail ESS (524) is in the MATH Level 5 fit "sensitivity, rho = 0.25". It is one hyperparameter in one sensitivity fit, with R-hat 1.0059. The main fits have a smallest bulk ESS of 1748.

## 4. Trend: linear or spline

Both trends were fitted without the family term and compared by PSIS-LOO on the marginal likelihood of each row (theta integrated out by adaptive Gauss-Hermite quadrature, 32 nodes). The spline is a cubic B-spline with 3 interior knots at quantiles of the release dates.

| benchmark | trend | ELPD difference from the better trend | SE of the difference | effective parameters | Pareto k above 0.7 | version SD (logit) |
|---|---|---|---|---|---|---|
| GPQA Diamond | linear | -2.1 | 3.2 | 4.6 | 0 | 0.64 |
| GPQA Diamond | spline | 0.0 | 3.2 | 8.4 | 0 | 0.63 |
| OTIS Mock AIME 2024-2025 | linear | -4.9 | 4.1 | 3.4 | 0 | 1.37 |
| OTIS Mock AIME 2024-2025 | spline | 0.0 | 4.1 | 8.1 | 0 | 1.34 |
| MATH Level 5 | linear | 0.0 | 2.7 | 3.0 | 0 | 1.01 |
| MATH Level 5 | spline | -0.6 | 2.7 | 7.0 | 0 | 0.99 |

Rule, fixed in `model.choose_trend`: use the spline only if it beats the linear trend by more than 2 standard errors of the difference on some benchmark and is not worse by that margin on any. The trend used is **linear** on the logit scale. The spline's largest lead is 1.2 standard errors of the difference, on OTIS Mock AIME 2024-2025; on MATH Level 5 it is behind by 0.2. During development the spline version of one Student-t fit also reached an R-hat of 1.011, a second and weaker reason to prefer the simpler trend.

## 5. Hyperparameters

| benchmark | version SD tau (90% interval) | family SD (90% interval) | trend slope, logits per year |
|---|---|---|---|
| GPQA Diamond | 0.39 (0.34 to 0.45) | 0.51 (0.44 to 0.59) | 1.22 |
| OTIS Mock AIME 2024-2025 | 1.07 (0.94 to 1.21) | 0.86 (0.66 to 1.05) | 2.91 |
| MATH Level 5 | 0.59 (0.44 to 0.78) | 0.80 (0.61 to 0.97) | 2.84 |

`tau` is the spread of model versions around trend plus family, on the logit scale. At 80% accuracy one logit is 16 points, so the GPQA Diamond value of 0.39 is about 6 points. The family SD is larger than the version SD on GPQA Diamond and MATH Level 5 and smaller on OTIS Mock AIME 2024-2025. Either way it is far from zero, so the family term is doing real work: versions of one model resemble each other more than they resemble other models of the same date.

## 6. How much pooling moves the estimates

All figures are in percentage points of accuracy unless marked.

| benchmark | questions | median move | 90th percentile | largest | rows moving over 1 point | top 15 median move | median share of distance to target | Spearman, published vs estimate | top 10 unchanged | top 15 median interval width |
|---|---|---|---|---|---|---|---|---|---|---|
| GPQA Diamond | 198 | 0.36 | 1.06 | 2.9 | 11% | 0.69 | 14% | 0.9990 | 10 of 10 | 4.3 |
| OTIS Mock AIME 2024-2025 | 45 | 0.69 | 1.83 | 4.6 | 38% | 0.29 | 9% | 0.9973 | 1 of 10 | 1.5 |
| MATH Level 5 | 1324 | 0.03 | 0.10 | 0.2 | 0% | 0.06 | 1% | 0.9999 | 10 of 10 | 1.4 |

Plainly: pooling changes little. The median move is 0.36 points at 198 questions and 0.03 points at 1,324. It is largest at 45 questions, where the median is 0.69 points and 38% of rows move more than 1 point. The ranking by model estimate is almost the ranking by published score (Spearman at least 0.997). The low "top 10 unchanged" count on OTIS comes from the ceiling: 20 versions are tied at the top published score, so the published top 10 is arbitrary, and the model places 8-run rows just below 100% above them (section 11).

The reason is that the published scores are precise relative to how much models differ. "Share of distance to target" is the fraction of the gap between published score and pooling target that the estimate closes, on the logit scale: a median of 14% on GPQA Diamond and 1% on MATH Level 5.

What the model adds is therefore not a new ranking. It adds intervals that account for both the sampling error and the spread of models, a downward correction for the leaders on GPQA Diamond, 0.69 points at the median of the top 15 (the highest published scores are partly luck), and probabilities for pairwise comparisons.

## 7. Rankings and pairwise comparisons

"Told apart" means the posterior probability that the higher-ranked version is truly better is at least 0.90.

| benchmark | scope | adjacent pairs | told apart, correlation 0 | told apart, correlation 0.25 | told apart, correlation 0.5 | told apart, correlation 0.75 |
|---|---|---|---|---|---|---|
| GPQA Diamond | all ranks | 348 | 2 | 3 | 4 | 5 |
| GPQA Diamond | top 15 | 14 | 0 | 0 | 0 | 0 |
| OTIS Mock AIME 2024-2025 | all ranks | 326 | 0 | 0 | 0 | 0 |
| OTIS Mock AIME 2024-2025 | top 15 | 14 | 0 | 0 | 0 | 0 |
| MATH Level 5 | all ranks | 107 | 17 | 20 | 25 | 29 |
| MATH Level 5 | top 15 | 14 | 0 | 0 | 1 | 1 |

| benchmark | top published score | versions sharing that score | top model estimate | P(it is truly first) | other versions not separable from it at 90% |
|---|---|---|---|---|---|
| GPQA Diamond | gpt-6.2-astra_max | 1 | gemini-4-hydrogen_xhigh | 0.17 | 16 |
| OTIS Mock AIME 2024-2025 | gpt-6.2-sol_max | 20 | claude-fable-5-2_max | 0.07 | 30 |
| MATH Level 5 | gpt-5-2025-08-07_high | 1 | gpt-5-2025-08-07_high | 0.43 | 5 |

Adjacent ranks are close by construction, so the count of adjacent pairs mostly reflects how crowded the table is: the median gap between neighbours on GPQA Diamond is 0.12 points. A more useful question is how far down the table one has to go from a given version to find one it can be told apart from.

| benchmark | median gap between neighbours (points) | median ranks down to the nearest separable version | gap at that distance (points) | same, top 15: ranks | same, top 15: gap (points) |
|---|---|---|---|---|---|
| GPQA Diamond | 0.12 | 26 | 4.5 | 24 | 2.6 |
| OTIS Mock AIME 2024-2025 | 0.14 | 28 | 8.6 | 30 | 1.2 |
| MATH Level 5 | 0.57 | 3 | 2.2 | 4 | 0.9 |

**The gap at the top of GPQA Diamond.** The general curves in figure 3 are drawn at fixed accuracy levels with one run per model. The top 15 published scores on GPQA Diamond sit at a median of 95.8%, and 11 of the 15 have 8 runs. At that accuracy and run count the minimum detectable gap is 2.43 points, using these rows' own run-to-run share of 14% (12% as the lower bound that needs no run count, which gives 2.45). Their published standard errors give 2.44 points directly, with no formula. With one run each it would be 2.59, so the extra runs buy little here. The run-to-run share used for the general curves near this accuracy is 36%, taken over all three benchmarks; it does not hold for these rows and would give 2.14 points, which understates the gap. The 15 scores span 2.53 points, 1.04 times the gap. On published scores alone, 2 of the 105 pairs differ by more than their own standard errors require, the largest by 2% over the gap needed. In the model, which pulls the leaders down, 0 of the 105 pairs among its top 15 reach 0.90.

**The correlation columns.** All models answer the same questions, so the question-sampling part of their errors is positively correlated and partly cancels in a comparison. The model treats rows as independent, which makes every pairwise probability conservative (closer to 0.5 than it should be). The published data cannot say how strong the correlation is, because that needs per-question results. The columns show what happens under an assumed correlation between two models' per-question success probabilities. Each is a refit with `n_eff` divided by `1 - correlation * q`, where q is the question-sampling share of that row's published variance. Run-to-run noise is independent across models and is left alone. Rows with no variance split get the benchmark's median single-run share. This adjustment is right for two models with similar scores, which adjacent ranks are, and it makes the individual intervals too narrow, so only the pairwise columns should be read from those fits. Correlation 0 is the result reported everywhere else.

## 8. Robustness: Student-t version effects

Refit with `theta_m ~ StudentT(4, trend + family, tau)` so that an unusual version is not pulled as hard.

| benchmark | largest change (points) | median change (points) | largest change in top 15 (points) | Spearman, normal vs Student-t |
|---|---|---|---|---|
| GPQA Diamond | 1.27 | 0.12 | 0.18 | 0.9999 |
| OTIS Mock AIME 2024-2025 | 1.59 | 0.17 | 0.19 | 0.9999 |
| MATH Level 5 | 0.06 | 0.01 | 0.02 | 1.0000 |

The estimates for the top 15 change by at most 0.19 points. The largest change anywhere is 1.6 points.

## 9. Simulation check of the intervals

For each replicate, true accuracies are drawn from the fitted hierarchy (posterior-mean trend, family SD and version SD) with the real release dates, families, question counts and run counts. Per-question success probabilities are drawn from a Beta distribution matched to the benchmark's observed split between question variance and run-to-run variance, then K runs of 0/1 outcomes per question. Each simulated model is reduced to a score and a question-clustered standard error, exactly what Epoch publishes, and the same model code is fitted. Rows whose real run count is unknown get the benchmark's median.

Two scenarios. "Independent questions" matches the model's assumption (40 replicates per benchmark). "Shared difficulty" draws per-question probabilities through a Gaussian copula with correlation 0.5, so models find the same questions hard (20 replicates per benchmark).

**Coverage of 90% intervals: 0.891** over 31,360 intervals in the independent scenario.

| scenario | benchmark | replicates | intervals | coverage | single-run rows | rows at 0% or 100% | estimated top 15 | true top 15 | replicate range |
|---|---|---|---|---|---|---|---|---|---|
| independent questions | GPQA Diamond | 40 | 13960 | 0.900 | 0.894 |  | 0.888 | 0.868 | 0.854 to 0.920 |
| independent questions | OTIS Mock AIME 2024-2025 | 40 | 13080 | 0.881 | 0.899 | 0.910 | 0.752 | 0.807 | 0.838 to 0.914 |
| independent questions | MATH Level 5 | 40 | 4320 | 0.894 | 0.891 |  | 0.875 | 0.875 | 0.815 to 0.935 |
| shared difficulty, correlation 0.5 | GPQA Diamond | 20 | 6980 | 0.911 | 0.898 |  | 0.907 | 0.893 | 0.848 to 0.951 |
| shared difficulty, correlation 0.5 | OTIS Mock AIME 2024-2025 | 20 | 6540 | 0.879 | 0.895 | 0.882 | 0.733 | 0.827 | 0.761 to 0.927 |
| shared difficulty, correlation 0.5 | MATH Level 5 | 20 | 2160 | 0.883 | 0.900 |  | 0.883 | 0.883 | 0.648 to 0.963 |

Reading the table:

- Coverage by benchmark is 0.900, 0.881, 0.894, each within 0.03 of 0.90. The truths come from the fitted prior, which is the favourable case for a Bayesian interval. The check is mainly of the likelihood approximation (`n_eff`) and of the rows at the boundary.
- Single-run rows are covered at 0.896 and rows at 0% or 100% at 0.910, so neither special case is where coverage is lost.
- **The top of the ranking is covered less well, and on OTIS badly.** For the 15 versions the model ranks highest, the rows a reader looks at first, coverage is 0.888 on GPQA Diamond, 0.752 on OTIS Mock AIME 2024-2025, 0.875 on MATH Level 5. For the 15 versions that are truly best it is 0.850 overall, which is expected to fall short because pooling pulls the best versions down toward the trend. The OTIS figure is a real defect. The likely cause, which I have not tested separately: near the ceiling a row's published standard error rests on one or two missed questions, so it understates question-sampling error and `n_eff` overstates the evidence. With 8 runs of 45 questions, 359 correct answers of 360 get 367 effective questions while 360 of 360 get 45. Smoothing the standard errors toward a benchmark-level variance function would be the standard remedy. It is not done here.
- Shared question difficulty leaves average coverage of single-model intervals at 0.894, because correlation between models does not change any one model's sampling error. It does make replicates differ more: coverage within a single replicate ran from 0.648 to 0.963. When every model sees the same hard questions, all the intervals can miss in the same direction. The real data is one such replicate.

| scenario | benchmark | mean abs error, published score (points) | mean abs error, model estimate (points) | divergent transitions | fits with any |
|---|---|---|---|---|---|
| independent questions | GPQA Diamond | 1.936 | 1.858 | 0 | 0 |
| independent questions | OTIS Mock AIME 2024-2025 | 3.088 | 2.969 | 0 | 0 |
| independent questions | MATH Level 5 | 0.671 | 0.670 | 23 | 1 |
| shared difficulty, correlation 0.5 | GPQA Diamond | 1.793 | 1.764 | 0 | 0 |
| shared difficulty, correlation 0.5 | OTIS Mock AIME 2024-2025 | 2.908 | 2.846 | 0 | 0 |
| shared difficulty, correlation 0.5 | MATH Level 5 | 0.734 | 0.729 | 0 | 0 |

The model estimate has a smaller mean absolute error than the published score in 6 of the 6 rows, by at most 4.0%. That is the size of the gain from pooling here. The divergent transitions are in the short simulation fits only.

Adjacent pairs in the simulated rankings:

| scenario | benchmark | adjacent pairs | mean stated probability | share ordered correctly | pairs called at 90% | of those, correct |
|---|---|---|---|---|---|---|
| independent questions | GPQA Diamond | 13920 | 0.531 | 0.532 | 44 | 0.955 |
| independent questions | OTIS Mock AIME 2024-2025 | 13040 | 0.523 | 0.519 | 0 |  |
| independent questions | MATH Level 5 | 4280 | 0.723 | 0.724 | 841 | 0.956 |
| shared difficulty, correlation 0.5 | GPQA Diamond | 6960 | 0.531 | 0.535 | 15 | 0.933 |
| shared difficulty, correlation 0.5 | OTIS Mock AIME 2024-2025 | 6520 | 0.524 | 0.529 | 0 |  |
| shared difficulty, correlation 0.5 | MATH Level 5 | 2140 | 0.722 | 0.741 | 385 | 0.995 |

| scenario | stated probability | pairs | mean stated | share correct |
|---|---|---|---|---|
| independent questions | (0.499, 0.6] | 23011 | 0.528 | 0.533 |
| independent questions | (0.6, 0.7] | 1843 | 0.640 | 0.655 |
| independent questions | (0.7, 0.8] | 891 | 0.746 | 0.741 |
| independent questions | (0.8, 0.9] | 617 | 0.850 | 0.854 |
| independent questions | (0.9, 1.0] | 882 | 0.963 | 0.956 |
| shared difficulty, correlation 0.5 | (0.499, 0.6] | 11478 | 0.528 | 0.540 |
| shared difficulty, correlation 0.5 | (0.6, 0.7] | 956 | 0.640 | 0.674 |
| shared difficulty, correlation 0.5 | (0.7, 0.8] | 467 | 0.748 | 0.775 |
| shared difficulty, correlation 0.5 | (0.8, 0.9] | 340 | 0.849 | 0.903 |
| shared difficulty, correlation 0.5 | (0.9, 1.0] | 397 | 0.961 | 0.992 |

With independent questions, pairs the model calls at 90% or more are ordered correctly 95.6% of the time (885 pairs). With shared difficulty the figure is 99.2% (400 pairs), and the stated probabilities run below the share correct. This is the direction claimed in section 7: ignoring the correlation understates how often the higher-ranked model is truly better.

## 10. Direction of shrinkage (verification check 4)

The brief asked for a test that estimates lie between the raw score and the benchmark mean and that rows with more runs shrink less. The pooling target is now trend plus family, so `tests/test_shrinkage.py` tests against that target instead of one benchmark mean:

1. every estimate lies between the published score and its pooling target (tolerance 0.2 points for Monte Carlo error and the curvature of the logit);
2. no estimate moves away from its target by more than Monte Carlo error, and every move large enough to resolve is toward the target. The first version of this test had no allowance and failed on one row of MATH Level 5 that has about 2,500 effective questions and moved 0.01 points;
3. on the real fits, the share of the distance covered rises with the row's sampling variance (Spearman above 0.5 on each benchmark);
4. in a controlled synthetic fit with twin rows that differ only in run count, the 16-run twins move less than the 1-run twins.

`make all` runs these and `docs/status.json` records the result.

## 11. Known weak points

1. **OTIS Mock AIME at the ceiling.** 20 versions score 100% with a standard error of 0. They enter as 45 of 45, so the model ranks 8-run rows at 99.7% above them (figure 1, middle panel). If those rows really have 8 runs, they belong on top. In simulation the intervals for the top 15 on OTIS cover 75% instead of 90% (section 9), so they are too narrow. The order among the 31 OTIS versions that cannot be separated from the leader is not informative either way, and no adjacent pair on OTIS can be told apart at any assumed correlation.
2. **Run counts are inferred.** The smallest run count consistent with a row's score and standard error equals the true count in about 88% of simulated rows and half of it in about 12%. The ranking model does not use run counts, only standard errors. The variance split does, which is why every variance estimate is reported with a lower bound that needs no run count.
3. **Single-run rows.** 217 of 680 rows on GPQA Diamond and OTIS have one run, so their run-to-run variance cannot be estimated. 167 of them were started between 2026-07-11 and 2026-08-28, and 133 of those are models released before July 2026. No row started since September 2026 has a single run (66 have two or more, 15 are at 100% on OTIS).
4. **The correlation sensitivity is an approximation**, as described in section 7. It assumes one correlation for every pair and similar scores within a pair.
5. **Family effects rest on few versions.** On GPQA Diamond 66 of 239 families have more than one version. For the rest the family and version effects are separated only by the priors.
6. **A linear trend on the logit scale** cannot represent a change of pace. The spline was not clearly better, but it was not clearly worse.
7. **MATH Level 5 stops in 2025.** Its newest model was released on 2025-10-15, so its ranking says nothing about current models.
8. **The minimum detectable gap** is the observed score gap at which the probability that the higher-scoring model is truly better reaches 0.90. It uses a normal approximation, a flat prior on the true gap, the same accuracy for both models, and one run-to-run share per accuracy level (43% at 50% accuracy, 35% at 80% accuracy, 36% at 95% accuracy), taken as the median over multi-run rows scoring within 10 points of that level. The share is lower among the GPQA Diamond top 15, so their gap is computed from their own share (section 7).
