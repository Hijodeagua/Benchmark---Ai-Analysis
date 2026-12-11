# Decisions

Routine choices, each with the alternative that was rejected. Newest at the bottom.

## Phase 1

1. **Commit the raw ZIP and run from that snapshot.** `make all` verifies it against `data/raw/manifest.json`; `make refresh` pulls a new one. Rejected: download on every run. Epoch replaces the ZIP daily, so the numbers in the reports would drift.
2. **Use the ZIP, not the `epochai` Python client.** Rejected: the client. It reads Airtable and needs an API key.
3. **Score column is `Best score (across scorers)`.** Epoch's `benchmark_metadata.csv` names it as the score column. Rejected: `mean_score`. The two differ in 6 rows.
4. **One row is one model version, including its reasoning setting.** Rejected: collapsing to one row per model family. That needs a hand-built mapping, and picking the best setting per family biases scores upward.
5. **Infer question counts and run counts from the score and standard error.** Neither is a column. Rejected: trusting the site's statement of 16 runs. It holds for a minority of rows.
6. **Treat the inferred run count as a lower bound.** A smaller K than the true one also fits in about 1 row in 8. Rejected: reporting it as exact, which my first draft did until a simulation test showed otherwise.
7. **Three benchmarks: GPQA Diamond, OTIS Mock AIME 2024-2025, MATH Level 5.** Rejected: adding Furniture Assembly as a fourth. It has at most 2 runs per model and 48 models.
8. **Do not download Epoch's Inspect logs.** They hold per-question results but also question text and transcripts, and Epoch gates its log viewer against automated access. Rejected: using them for a bootstrap over questions.
9. **Keep unverified rows in the ranking, leave them out of the variance split.** This is the default pending TW's answer. Rejected for now: dropping all 30, which removes models from the top of the GPQA Diamond table.
10. **NumPyro for the hierarchical model.** Rejected: PyMC. The simulation check refits the model many times and NumPyro's compiled sampler is faster for that.
11. **`status.json` records HEAD at the time it was generated.** That is the parent of the commit that contains the file. Rejected: a second commit just to stamp the hash, because the brief wants status updated in the same commit as the work.
12. **Statuses are computed from files and test results; open questions are the only hand-written input** (`docs/open_questions.json`). Rejected: a hand-kept checklist.
13. **README counts as done only when `make all` covers every stage.** Rejected: marking it done now, when the later stages do not exist yet.
14. **The browser check for the progress page is a Node script outside `make all`.** Rejected: Python Playwright inside the pipeline. It would add a browser download to every reproduction.
15. **Pinned with a full lock file** (`requirements.txt`, generated from `requirements.in`). Rejected: pinning only top-level packages.
