# Decisions

Routine choices, each with the alternative rejected.

1. **Location: `tracker/` inside Benchmark---Ai-Analysis.** TW chose this repo; the folder keeps the finished analysis untouched. Rejected: a new repo (TW said not to create one) and the repo root (would mix with the frozen work sample).
2. **Nightly workflow at `.github/workflows/tracker-nightly.yml`.** GitHub only reads workflows at the repo root. It runs with `working-directory: tracker` and commits only `tracker/` paths.
3. **First live data pull runs on GitHub Actions.** The build sandbox could not reach the four hosts. Rejected: mocking live data.
4. **Arena via the Hub parquet API, not the `datasets` library.** Fewer dependencies, same files. Rejected: `datasets` (large install).
5. **Arena standard error from `variance`.** Falls back to the 95% interval width / 3.92. Rejected: treating the interval width as if it were 90%.
6. **Tier rule: two-sided 90% test on the gap, z = 1.645, reference = best model left.** Matches the spec. Rejected: chaining (comparing each model with the one just above it), which lets tier 1 stretch indefinitely.
7. **Tier 4 = everything after three tiers.** The spec allows up to four tiers.
8. **Score bands when a feed has no standard errors:** rescale to 0..1, cut at 0.90 / 0.75 / 0.50, log scale for prices. Labelled "no uncertainty available". Rejected: fixed-width bands on raw scores, which depend on units.
9. **A feed uses uncertainty only when every entry has a standard error.** Otherwise bands for the whole feed. Rejected: mixing methods within one list.
10. **Domain tier = most common tier among uncertainty feeds that cover the model (ties go to the better tier); bands only if none.** Support shows "agree of total" feeds. Rejected: best tier from any feed (too generous) and averaging tiers (not a tier).
11. **One row per canonical model per feed: the best score among its source names** (for example Epoch's `_high` and `_max` effort settings both map to one model). Rejected: listing each effort setting as a separate model, which floods the tables.
12. **Registry seeded from Epoch `model_metadata.csv` (model group = canonical model), then Artificial Analysis.** Arena and OpenRouter map onto it. Seeding adds records; it never merges two different names.
13. **Auto-match only on exact normalized names** (lowercase, punctuation and `org/` prefix dropped). Dates and version suffixes are kept, so `gpt-4o-2024-05-13` never auto-merges with `gpt-4o`. Fuzzy matches (difflib, cutoff 0.75) are suggestions only, in `reports/unmatched.md`. Rejected: fuzzy auto-merge.
14. **Unmatched names stay on the page as provisional entries** (id `source~name`). Rejected: dropping them, which would hide models.
15. **Epoch agentic feed = MirrorCode.** The only Epoch-run long-task agent benchmark with enough models. Rejected: SpireClimb (22 rows), and `_external` agent benchmarks (not Epoch-run).
16. **Added OpenRouter tau2-bench airline to Agentic.** CC BY export with run-level spread. Rejected: leaving Agentic with one fewer source.
17. **Arena history stored aggregated** (best rating per date per lab, and per open/closed). Keeps nightly commits small. Rejected: storing every historical row (several MB a day in git).
18. **Last good payload per source cached in `data/cache/`.** A failed source reuses it and is marked failed with the date of its last success. Rejected: dropping the source for the day.
19. **Leader = top point estimate per feed**, used only for the "new leader" entry in changes.json and never presented as "best". Rejected: a domain-level leader, which would need a composite score the spec forbids.
20. **Unexpected adapter exceptions count as schema changes** (exit 2, issue opened). Rejected: silently continuing.
21. **Usage share (OpenRouter rankings-daily) left out of v1** although a sanctioned export exists, because the spec puts usage share in v2.
22. **Newest-model card (added at TW's request).** Shows the five most recent releases in the registry by release date, the newest one's tier in each domain, and its predecessor in the same product line (same lab, same name once versions and sizes are dropped). Rejected: "newest scored model", which hides a release until a leaderboard catches up.
23. **Coverage links are hand-picked in `data/registry/links.json`.** The pipeline never fetches them. Rejected: an automatic news feed, which would need scraping or an API outside the four sources.
24. **Domain tier = mean of source tiers, rounded (halves to the better tier)** (changed 2026-12-13 after TW flagged Claude Opus 4.7 at the top of coding). Rejected: the earlier "most common tier, ties to the better tier", which put a model in tier 1 when one source said 1 and another said 4.
25. **Stale feeds do not vote.** A feed whose newest scored model is more than 90 days older than the newest model scored by any feed in the same domain is shown with a note but excluded from the domain tier (Epoch SWE-bench Verified is the current case: newest model June 2026). Rejected: equal votes, which let a feed that never scored the newest models rate older ones as tied with the top.
26. **Within a tier, rows are ordered by number of voting sources, then mean source tier, then average standardized score** (log scale for price feeds). Rejected: alphabetical by id, which read as a ranking.
27. **Feeds where most models tie do not vote.** If more than half of a feed's models land in tier 1 (OpenRouter tau2 airline: 95 of 138), it is shown with a note but excluded from domain tiers, so being covered by it no longer lifts a model. Rejected: counting it, which made models with tau2 results outrank newer ones without. Models scored only by such a feed get no domain tier.
28. **One headline source per domain decides the tier** (TW, 2026-12-13: blended tiers failed the eye test). Coding = Arena WebDev, agentic = Arena Agent, writing and everyday already have one source. Other sources stay in the data as context. Rules 24 to 27 apply only to a domain without a headline. Rejected: averaging tiers across sources whose scales and coverage differ.
29. **Grade = percentile within the domain (100 = top, 0 = bottom)**, shown beside the tier (TW, 2026-12-13: tiers alone lump all of tier 4 together). Rejected: Elo-based win probability, which only works for Arena feeds.
30. **Chart colors: up to three labs the reader picks (chips), everything else grey.** The validated palette clears all-pairs checks for three hues only, so Alibaba (Qwen) and Moonshot AI are added as selectable labs, not as permanent fourth and fifth colors. Rejected: five fixed lab colors, which fail the normal-vision and CVD floors.
31. **Lab names normalized** (LAB_ALIASES) so Google/Google DeepMind, meta/Meta AI, etc. filter as one lab.
32. **Released filter** (any time, 3, 6, 12 months) applies to the table and charts; models without a release date drop out when it is set.
33. **Grade = distance from the top score, not rank** (TW, 2026-12-14: a rank percentile of 99 in tier 2 was meaningless). Arena ratings: 2 x expected win rate vs the top model (100 pts behind = 72). Other scores: min-max between lowest and highest. Replaces #29.
