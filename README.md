# How much of the gap between AI models on benchmarks is real?

Public leaderboards rank AI models by benchmark score. This project asks how much of the gap between two models is signal and how much is noise, using Epoch AI's published results for the benchmarks it runs itself. It works out how far apart two scores must be before their order means something, separates run-to-run variance from question-sampling variance, and reports rankings with uncertainty intervals from a hierarchical model that partially pools scores within each benchmark toward a release-date trend and a model-family effect.

**Start with [`reports/writeup.md`](reports/writeup.md).** It is about 1,200 words with four figures. [`reports/writeup_plain.md`](reports/writeup_plain.md) is a 300-word version for readers with no statistics background. [`reports/model_diagnostics.md`](reports/model_diagnostics.md) has the model specification, convergence checks, simulation coverage and known weak points. The state of every requirement and verification check is in [`docs/status.json`](docs/status.json), rendered by [`docs/index.html`](docs/index.html).

## How this was built

Built by Tremayne Watterson with an AI coding agent (Claude Code). I set the question, requirements and review gates; the agent wrote the code and drafted the reports; every modeling choice is logged in reports/decisions.md.

## Reproduce

```bash
make all
```

This creates a virtual environment from the pinned `requirements.txt`, verifies the committed data snapshot against its recorded hashes, then regenerates the audit, the variance tables, the model fits, the simulation check, the diagnostics report, the figures and the write-up, runs the tests, and rewrites the status file. It takes about 17 minutes on 4 cores once the packages are installed, most of it the model fits and the simulation. It needs Python 3.11 or later (developed on 3.13) and no API keys or network access beyond installing packages.

The sampler is seeded, so a rerun on the same machine reproduces the tables. On other hardware the last digits of the posterior summaries can differ by Monte Carlo error.

Other targets:

| Command | What it does |
|---|---|
| `make test` | Run the test suite |
| `make refresh` | Download the current ZIP from Epoch and rewrite the manifest. Epoch updates the file daily, so results will then differ from the committed reports. |
| `make check-page` | Browser check of the progress page at 390px. Needs Node with Playwright. |
| `make fresh-clone` | Clone the pushed commit into a temporary directory, run `make all` there with a new virtual environment, and compare the regenerated write-ups, numbers and figures with the committed ones. About 20 minutes. |

## What is here

| Path | Contents |
|---|---|
| `data/raw/` | The Epoch ZIP exactly as downloaded, plus `manifest.json` with retrieval time and SHA-256 hashes |
| `data/processed/analysis_set.csv` | One row per model version for the chosen benchmarks, with inferred run counts |
| `reports/writeup.md` | The write-up: findings, method, limitations |
| `reports/writeup_plain.md` | The same findings in about 300 words for non-specialists, built around figure 4 |
| `reports/data_audit.md` | What the data contains, which benchmarks were chosen, and why |
| `reports/model_diagnostics.md` | Model specification, convergence, how much pooling moves the estimates, simulation coverage, known weak points |
| `reports/figures/` | The four figures, PNG and SVG |
| `reports/results.json` | The numbers the reports quote, collected from the tables |
| `reports/tables/writeup_numbers.csv` | Each number in the two write-ups and the explainer notes, with the `results.json` entry it comes from |
| `reports/explainer_notes.md` | Plain-language notes on the method, and the questions a skeptical reader is likely to ask |
| `reports/verification/` | Machine-readable results of the verification checks |
| `reports/decisions.md` | Each routine choice and the alternative that was rejected |
| `reports/tables/` | CSV tables behind the reports |
| `src/` | In pipeline order: `download.py`, `audit.py`, `variance.py`, `model.py`, `simulate.py`, `summarize.py`, `figures.py`, `writeup.py`, `update_status.py`. Shared code: `epochdata.py` (loading, run-count inference), `hmodel.py` (the model and sampler). `fresh_clone.py` is the fresh-clone check. |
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
