# Data sources

Checked 2026-12-11. Every number on the page comes from one of these sources and is shown with its attribution. No LLM calls, no paid APIs, no scraping.

| Source | Access | License or terms | In v1? |
|---|---|---|---|
| LMArena leaderboard dataset | Hugging Face parquet API, public | CC BY 4.0 | Yes |
| Epoch AI Benchmarking Hub | Public ZIP download | CC BY 4.0 | Yes |
| Artificial Analysis | Free Data API, needs a free key | Free API: attribution required | Yes, once `AA_API_KEY` is set |
| OpenRouter dataset exports | Public CSV exports | CC BY 4.0 | Yes (tau2-bench airline) |
| OpenRouter `/api/v1/models` | Public JSON endpoint | Site ToS, unclear for this use | **Off, waiting for TW** |
| OpenRouter token-share rankings | Public CSV export (`rankings-daily`) | CC BY 4.0 | Not used (usage share is v2) |

## 1. LMArena leaderboard dataset

- URL: https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset (announcement: https://arena.ai/blog/arena-leaderboard-dataset/)
- License: the dataset card lists `cc-by-4.0`. The blog post states no further terms.
- Access: `https://huggingface.co/api/datasets/lmarena-ai/leaderboard-dataset/parquet/{subset}/full`, the Hub's documented parquet listing. No scraping.
- Subsets used: `text_style_control` (categories overall, coding, creative writing), `webdev`, `agent`. Split `full` holds every published leaderboard, so history comes from the same pull.
- Fields used: model_name, organization, license (open or proprietary), rating, rating_lower, rating_upper, variance, vote_count, category, leaderboard_publish_date. Agent subsets use score and score_ci_lower/upper instead.
- Uncertainty: standard error = sqrt(variance). Where variance is missing, (upper - lower) / (2 x 1.96), assuming the published interval is 95%.
- Attribution shown: "LMArena (lmarena.ai), leaderboard-dataset on Hugging Face, CC BY 4.0".

## 2. Epoch AI Benchmarking Hub

- URL: https://epoch.ai/benchmarks/use-this-data, file https://epoch.ai/data/benchmark_data.zip
- License: "free to use, distribute, and reproduce provided the source and authors are credited under the Creative Commons Attribution license" (README inside the ZIP). Benchmark questions belong to their creators; files ending `_external` carry the original project's license.
- Used: only Epoch-run files (no `_external` suffix), which carry `stderr`.
  - `swe_bench_verified.csv` for Coding.
  - `mirrorcode.csv` (long-horizon agentic coding, Epoch-run) for Agentic. The only other Epoch-run agent benchmark is SpireClimb (22 rows, game-playing), left out.
  - `model_metadata.csv` for release date, organization, accessibility (open or closed weights) and model group. This is the registry's main metadata source.
- Attribution shown: "Epoch AI, 'Capabilities & benchmarking', epoch.ai, CC BY".

## 3. Artificial Analysis

- URL: https://artificialanalysis.ai/, docs https://artificialanalysis.ai/data-api/docs, endpoint `GET https://artificialanalysis.ai/api/v2/language/models` with header `x-api-key`.
- Terms: the API docs say "Attribution is required for all use of our free API. Please provide attribution to https://artificialanalysis.ai/" and that a visible byline or footer link is enough. The free tier allows 100 requests per 24 hours; one nightly pull uses one or two (200 models per page).
- Caveat: the site's Terms of Use (personal, non-commercial use of the website) cover the website, not the API, and I could not find the separate "Data Platform Terms" the docs mention. This use (free, public, attributed, non-commercial page) matches what the API docs describe. **TW may want to read the Data Platform Terms when creating the key.**
- Fields used: name, slug, model_creator.name, release_date, licensing.is_open_weights, openrouter_api_id, pricing (input, output, blended 3:1), median output tokens per second. The Intelligence Index is stored but not shown in v1.
- Needs: a free account and key, stored as the GitHub secret `AA_API_KEY`. Without it the run skips this source and says so.

## 4. OpenRouter

- Dataset exports: https://openrouter.ai/api/v1/datasets/exports/README.md, license CC BY 4.0, public, no key. Suggested attribution: "Source: OpenRouter (openrouter.ai), licensed under CC BY 4.0."
  - Used: `benchmark-leaderboard/latest.csv`, tau2-bench airline rows, for Agentic. Standard error = accuracy_std_dev / sqrt(run_count), one provider row per model (the one with most runs).
  - Available but not used in v1: `rankings-daily` (token share of the top 50 models, trailing 30 days). It is a sanctioned export, so usage share can come in v2 without scraping.
- Models endpoint `https://openrouter.ai/api/v1/models` (pricing): the Terms of Service (https://openrouter.ai/terms, section 7.5) forbid using scripts "to scrape or copy information on the Site or Services", and section 12 says Materials, including data, may not be used "except as expressly authorized". The text does not settle whether a documented public API counts. **Per the spec this is a stop-and-ask item: it is switched off (`use_models_endpoint = False` in `pipeline/config.py`) until TW decides.** Cost data still comes from Artificial Analysis.

## Not used

- No X or Twitter data. No scraping of any leaderboard page.
