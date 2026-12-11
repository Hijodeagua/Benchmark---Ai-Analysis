# How much of the gap between AI models on benchmarks is real?

Public leaderboards rank AI models by benchmark score. This project asks how much of the gap between two models is signal and how much is noise, using Epoch AI's published results for the benchmarks it runs itself. It separates run-to-run variance from question-sampling variance, fits a hierarchical model that partially pools model scores within each benchmark toward a release-date trend and a model-family effect, and reports rankings with uncertainty intervals.

**Status:** the data audit, variance decomposition, model, simulation check and figures are done. The write-up is not written yet. Live progress is in [`docs/status.json`](docs/status.json), rendered by [`docs/index.html`](docs/index.html).

## Reproduce

```bash
make all
```

This creates a virtual environment from the pinned `requirements.txt`, verifies the committed data snapshot against its recorded hashes, then regenerates the audit, the variance tables, the model fits, the simulation check, the diagnostics report and the figures, runs the tests, and rewrites the status file. It takes about 16 minutes on 4 cores once the packages are installed, most of it the model fits and the simulation. It needs Python 3.11 or later (developed on 3.13) and no API keys or network access beyond installing packages.

The sampler is seeded, so a rerun on the same machine reproduces the tables. On other hardware the last digits of the posterior summaries can differ by Monte Carlo error.

Other targets:

| Command | What it does |
|---|---|
| `make test` | Run the test suite |
| `make refresh` | Download the current ZIP from Epoch and rewrite the manifest. Epoch updates the file daily, so results will then differ from the committed reports. |
| `make check-page` | Browser check of the progress page at 390px. Needs Node with Playwright. |

## What is here

| Path | Contents |
|---|---|
| `data/raw/` | The Epoch ZIP exactly as downloaded, plus `manifest.json` with retrieval time and SHA-256 hashes |
| `data/processed/analysis_set.csv` | One row per model version for the chosen benchmarks, with inferred run counts |
| `reports/data_audit.md` | What the data contains, which benchmarks were chosen, and why |
| `reports/model_diagnostics.md` | Model specification, convergence, how much pooling moves the estimates, simulation coverage, known weak points |
| `reports/figures/` | The four figures, PNG and SVG |
| `reports/results.json` | The numbers the reports quote, collected from the tables |
| `reports/verification/` | Machine-readable results of the verification checks |
| `reports/decisions.md` | Each routine choice and the alternative that was rejected |
| `reports/tables/` | CSV tables behind the reports |
| `src/` | In pipeline order: `download.py`, `audit.py`, `variance.py`, `model.py`, `simulate.py`, `summarize.py`, `figures.py`, `update_status.py`. Shared code: `epochdata.py` (loading, run-count inference), `hmodel.py` (the model and sampler) |
| `tests/` | Tests, plus the browser check for the progress page |
| `docs/` | Static progress page and its `status.json` |

## Data and citation

The data comes from Epoch AI's AI Benchmarking Hub and is used under the [Creative Commons Attribution license](https://creativecommons.org/licenses/by/4.0/). The snapshot in `data/raw/` was retrieved on 11 Dec 2026 and is redistributed unmodified.

> Epoch AI, 'Capabilities & benchmarking'. Published online at epoch.ai. Retrieved from 'https://epoch.ai/benchmarks/use-this-data' [online resource]. Accessed 11 Dec 2026.

```bibtex
@misc{EpochLLMBenchmarkingHub2024,
  title = {{Capabilities & benchmarking}},
  author = {{Epoch AI}},
  year = {2026},
  month = {12},
  url = {https://epoch.ai/benchmarks/use-this-data},
  note = {Accessed: 11 Dec 2026}
}
```

Benchmark questions and answers belong to their creators. This project uses scores and metadata only. It does not use question content and does not run any model.
