# AI model tracker

Which AI models sit in the top tier for each use domain, what they cost, and how the frontier has moved. Tiers come from each source's own uncertainty: tier 1 is every model that cannot be separated from the top score at 90%. There is no cross-domain composite and no 1-to-N ranking.

This folder is independent of the benchmark analysis in the rest of the repository.

- Pipeline: Python 3.11+, `pipeline/`. Sources and terms: [docs/sources.md](docs/sources.md). Choices: [docs/decisions.md](docs/decisions.md).
- Outputs: `data/snapshots/YYYY-MM-DD.json`, `public/data/latest.json`, `public/data/changes.json` ([schema](docs/changes_schema.md)).
- Name matching: `data/registry/models.csv` and `mapping.csv`; review `reports/unmatched.md`.
- Nightly: `.github/workflows/tracker-nightly.yml` at the repo root, 06:17 UTC.

```bash
make all        # install, test, pull data, build the page
make test       # tests only
make dry-run    # two-day fixture run; checks changes.json lists exactly the planted differences
make offline    # rebuild outputs from cached source data, no network
```

Set `AA_API_KEY` to include Artificial Analysis. Without it that source is skipped and reported.
