# AI commentator accuracy study

Which public AI commentators make the most accurate dated claims about new model releases? Rules are fixed in [PROTOCOL-2026-12-11.md](PROTOCOL-2026-12-11.md), [PROTOCOL-AMENDMENT-2026-12-12.md](PROTOCOL-AMENDMENT-2026-12-12.md) and [PROTOCOL-AMENDMENT-2026-12-13.md](PROTOCOL-AMENDMENT-2026-12-13.md).

This folder is independent of the rest of the repository. It reads the tracker's model registry (`tracker/data/registry/`) for release dates and name matching, and writes only inside `commentator-study/`.

## Phase 2: launch registry and day-90 outcomes

```bash
pip install -r requirements.txt
python -m pytest -q tests     # offline, synthetic data
python -m study.run           # live pull; set OPENROUTER_API_KEY to include adoption
```

Live pulls run on GitHub Actions (`commentator-study-phase2`): on a pull request it shows the coverage report without committing, and run by hand it commits the outputs.

| Output | Contents |
| --- | --- |
| `data/launch_overrides.csv` | Hand-review decisions applied on every run: keep, merge or drop, plus corrected dates and classes (input) |
| `data/launches.csv` | Included launches: release date, day 90, arm, class |
| `data/outcomes_day90.csv` | One row per launch, domain, feed and scope: snapshot date, rank, tier |
| `data/domain_tiers_day90.csv` | Primary and secondary tier per launch and domain, with contested and stale flags |
| `data/top_labs_by_date.csv` | Labs holding the top three Arena text spots on each date (for the baseline) |
| `data/adoption_day90.csv` | OpenRouter top-10 status at day 90 (only with a key) |
| `reports/phase2_coverage.md` | Coverage by domain and the go/no-go result |

Sources: LMArena leaderboard dataset (CC BY 4.0), Epoch AI Benchmarking Hub (CC BY 4.0), OpenRouter rankings (CC BY 4.0; "Source: OpenRouter (openrouter.ai/rankings)").

No writer names or per-writer results are stored here before the publication gate in the protocol is met.
