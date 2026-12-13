# Protocol amendment 2

Dated: 2026-12-13. Amends `PROTOCOL-2026-12-11.md` and `PROTOCOL-AMENDMENT-2026-12-12.md`. Written before any claim was extracted.

## A10. The launch list is hand-reviewed, and the review is a committed input

TW reviewed all 195 launches from the first phase 2 run. Each decision is recorded in `data/launch_overrides.csv`, which the pipeline applies on every run. The filled review sheet is kept beside it as `data/launch_review_2026-12-13.csv`.

- **keep**: the launch stays. A hand-checked release date, class, display name or open-weights flag replaces the automatic value (`release_date_source = manual_review`).
- **merge**: the row is a reasoning-effort mode, an endpoint variant, a dated snapshot or a duplicate listing of another launch. Its Arena entries count as entries of that launch, so the best variant sets its tier (A3).
- **drop**: the row is outside the window (released before 2025) or has no discrete launch event (a rolling alias or a resolution SKU).

The rule used for dates is the protocol's existing one: first public availability, previews included. A launch that appears in later data but is not in the override file keeps its automatic values and is counted as not yet reviewed.

## A11. Arena ranks count launches, not leaderboard entries (fixes a phase 2 bug)

Found while choosing pilot launches, before any claim was extracted. The first phase 2 code ranked every Arena entry, so a lab's several effort variants of one model each took a rank and pushed other models down. Ranks and rank upper bounds are now computed after each launch is reduced to its best entry. This mostly changes Tier 2 versus Tier 3. Tier 1 can also change in rare cases, because a launch now uses the interval of its best-rated entry only.
