# Protocol amendment 1

Dated: 2026-12-12. Amends `PROTOCOL-2026-12-11.md`. Written while building phase 2, before any claim was extracted and before any outcome was joined to a claim. Each item fills a gap the first file left open; none was chosen after seeing a writer's results.

## A1. Epoch outcomes use evaluation dates (replaces the Wayback fallback in section 5)

Epoch's download has no dated snapshots, but each result carries the date its evaluation started. A model's day-90 tier on an Epoch benchmark is computed from the results whose evaluation started on or before that day 90 (`method = epoch_run_dates`). A model first evaluated after its day 90 is unrated on that benchmark. Where a file has no evaluation dates, results are limited to models released by day 90 instead (`method = epoch_reconstructed`). Wayback captures are not used.

Known limit: if Epoch re-ran a model and replaced its score, only the newer run is visible.

## A2. Tier 1 on Epoch (clarifies section 5.2)

"Within one standard error of the top score" means: top score minus the model's score is no more than the standard error of the difference, sqrt(se_top² + se_model²).

## A3. Tier 1 on Arena (clarifies section 5.2)

Rank upper bound = 1 + the number of entries on that leaderboard whose lower interval bound is above the model's upper bound. Tier 1 is a rank upper bound of 1. A model with several entries (effort or thinking variants) takes its best entry.

## A4. Snapshot choice (clarifies section 5)

The day-90 snapshot is the latest leaderboard published on or before release + 90 days. If it is more than 30 days older than day 90, the row is flagged `stale_snapshot`. A model missing from an existing leaderboard is Tier 3, marked unrated.

## A5. Several primary feeds (clarifies section 5.1)

Where a domain has more than one primary feed (coding), the domain tier is the worse of the tiers from feeds that rate the model.

## A6. Adoption window (clarifies T5 in section 3.1)

"Top 10 by tokens at day 90" uses total tokens over the 7 days ending on day 90, summed across a model's OpenRouter slugs. This needs an OpenRouter API key. Without one, T5 claims stay unscored.

## A7. Domains without an outcome source

Price-performance joins long context as logged but unscored until an open, dated price source is approved. (The tracker's OpenRouter pricing endpoint is switched off pending a terms decision.)

## A8. Model class is a name-based prefill until reviewed

`class` in `data/launches.csv` is filled from the model's name and marked `class_reviewed = false`. Class-scoped tiers are not used for scoring until the classes are hand-checked.

## A9. Agentic claims are scored only where dated results exist

Decided by TW on 2026-12-12 after the first phase 2 coverage run, which looked at outcome data only. No open agentic source has dated results for most 2025 launches. An agentic claim is scored only if at least one agentic source had results on or before the launch's day 90. Other agentic claims are logged and left unscored. This gap does not fail the phase 2 go/no-go check; a gap in any other domain still does.
