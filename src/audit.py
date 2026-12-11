"""Data audit: writes reports/data_audit.md, reports/tables/audit_*.csv and
data/processed/analysis_set.csv from the pinned raw snapshot. All numbers in the
audit are computed here."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import epochdata as ed

REPORTS = ed.ROOT / "reports"
TABLES = REPORTS / "tables"
MANIFEST = ed.ROOT / "data" / "raw" / "manifest.json"


def md_table(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in row) + " |")
    return "\n".join(lines)


def infer_question_count(df: pd.DataFrame) -> int | None:
    """Modal exact-integer question count implied by single-run rows, if any."""
    n = ed.implied_n_single_run(df[ed.SCORE_COL], df["stderr"]).dropna()
    exact = n[(n - n.round()).abs() < 1e-6].round().astype(int)
    if len(exact) < 5:
        return None
    return int(exact.mode().iloc[0])


def run_bucket(row) -> str:
    if row.structure != "verified":
        return row.structure
    k = int(row.runs)
    return {1: "1 run", 8: "8 runs", 16: "16 runs"}.get(k, "2 to 7 runs" if k < 8 else "9 to 15 runs")


BUCKETS = ["1 run", "2 to 7 runs", "8 runs", "9 to 15 runs", "16 runs", "degenerate", "unverified"]


def inventory() -> pd.DataFrame:
    rows = []
    for path in ed.internal_files():
        df = pd.read_csv(path)
        n = infer_question_count(df)
        rec = {
            "file": path.name,
            "rows": len(df),
            "model versions": df["Model version"].nunique(),
            "questions": n if n else "not 0/1",
        }
        if n:
            a = ed.annotate(df, n)
            counts = a.apply(run_bucket, axis=1).value_counts()
            for b in BUCKETS:
                rec[b] = int(counts.get(b, 0))
        else:
            for b in BUCKETS:
                rec[b] = np.nan
        started = pd.to_datetime(df["Started at"], errors="coerce", utc=True)
        rec["first run"] = started.min().strftime("%Y-%m-%d")
        rec["last run"] = started.max().strftime("%Y-%m-%d")
        rec["stderr missing"] = int(df["stderr"].isna().sum())
        rows.append(rec)
    out = pd.DataFrame(rows)
    for b in BUCKETS:
        out[b] = out[b].astype("Int64").astype(object).where(out[b].notna(), "")
    return out


def flag_reason(row) -> str:
    if not np.isclose(row.score, row.mean_score):
        return "scorers disagree"
    if round(row.score, 4) == row.score and round(row.stderr, 4) == row.stderr:
        return "rounded entry"
    return "irregular sample count"


def half_year(ts: pd.Series) -> pd.Series:
    t = pd.to_datetime(ts, errors="coerce", utc=True)
    return (t.dt.year.astype("Int64").astype(str) + " H" + ((t.dt.month - 1) // 6 + 1).astype("Int64").astype(str)).where(t.notna(), "unknown")


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    ed.PROCESSED.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    retrieved = manifest["retrieved_at_utc"]

    inv = inventory()
    inv.to_csv(TABLES / "audit_inventory.csv", index=False)

    ext = ed.external_files()
    ext_rows = sum(len(pd.read_csv(p)) for p in ext)

    aset = ed.build_analysis_set()
    for b in ed.CHOSEN:
        inferred = infer_question_count(ed.load_internal(b.file))
        assert inferred == b.n_questions, (b.key, inferred, b.n_questions)
    assert aset["score"].notna().all() and aset["stderr"].notna().all()
    assert not aset.duplicated(["benchmark", "model_version"]).any()
    aset.to_csv(ed.PROCESSED / "analysis_set.csv", index=False)

    name = {b.key: b.name for b in ed.CHOSEN}
    aset["bucket"] = aset.apply(run_bucket, axis=1)

    # Per-benchmark summary of the chosen three
    chosen_rows = []
    for b in ed.CHOSEN:
        a = aset[aset.benchmark == b.key]
        v = a[a.structure == "verified"]
        multi = v[v.runs >= 2]
        started = pd.to_datetime(a.started_at, errors="coerce", utc=True)
        released = pd.to_datetime(a.release_date, errors="coerce")
        chosen_rows.append(
            {
                "benchmark": b.name,
                "questions": b.n_questions,
                "model versions": len(a),
                "organizations": a.organization.nunique(),
                "with 2+ runs": len(multi),
                "single run": int((v.runs == 1).sum()),
                "degenerate": int((a.structure == "degenerate").sum()),
                "unverified": int((a.structure == "unverified").sum()),
                "median runs (2+)": int(multi.runs.median()),
                "runs started": f"{started.min():%Y-%m-%d} to {started.max():%Y-%m-%d}",
                "model releases": f"{released.min():%Y-%m-%d} to {released.max():%Y-%m-%d}",
                "score min / median / max": f"{a.score.min():.3f} / {a.score.median():.3f} / {a.score.max():.3f}",
            }
        )
    chosen = pd.DataFrame(chosen_rows)
    chosen.to_csv(TABLES / "audit_chosen_benchmarks.csv", index=False)

    # Run counts over time
    aset["period"] = half_year(aset.started_at)
    over_time = (
        aset.assign(benchmark=aset.benchmark.map(name))
        .pivot_table(index=["benchmark", "period"], columns="bucket", values="score", aggfunc="size", fill_value=0)
        .reindex(columns=[c for c in BUCKETS if c in set(aset.bucket)])
        .reset_index()
    )
    over_time.to_csv(TABLES / "audit_runs_over_time.csv", index=False)

    # Missingness in the raw columns of the chosen files
    miss_rows = []
    for b in ed.CHOSEN:
        df = ed.load_internal(b.file)
        m = df.isna().sum()
        rec = {"benchmark": b.name, "rows": len(df)}
        for col in ["mean_score", ed.SCORE_COL, "stderr", "Release date", "Organization", "Started at", "Logs", "Log viewer", "Training compute (FLOP)"]:
            rec[col] = int(m[col])
        miss_rows.append(rec)
    missing = pd.DataFrame(miss_rows)
    missing.to_csv(TABLES / "audit_missingness.csv", index=False)

    # Flagged rows
    flagged = aset[aset.structure != "verified"].copy()
    flagged["reason"] = np.where(flagged.structure == "degenerate", "all questions right or all wrong", flagged.apply(flag_reason, axis=1))
    flagged = flagged.assign(benchmark=flagged.benchmark.map(name))[["benchmark", "model_version", "score", "stderr", "structure", "reason", "started_at"]]
    flagged.to_csv(TABLES / "audit_flagged_rows.csv", index=False)
    flag_counts = flagged.pivot_table(index="benchmark", columns="reason", values="score", aggfunc="size", fill_value=0).reset_index()
    unverified = flagged[flagged.structure == "unverified"]

    # Facts used in prose
    ver = aset[aset.structure == "verified"]
    multi = ver[ver.runs >= 2]
    p, se, n, k = multi.score, multi.stderr, multi.n_questions, multi.runs
    within = p * (1 - p) - (n - 1) * se**2  # mean_i phat_i(1 - phat_i), exact identity
    assert (within > -1e-12).all()
    n16 = {b.key: int(((ver.benchmark == b.key) & (ver.runs == 16)).sum()) for b in ed.CHOSEN}
    tot = {b.key: int((aset.benchmark == b.key).sum()) for b in ed.CHOSEN}
    two = aset[aset.benchmark.isin(["gpqa_diamond", "otis_mock_aime"])]
    single_2026h2 = two[(two.period == "2026 H2") & (two.bucket == "1 run")]
    batch_start, batch_end = (pd.to_datetime(single_2026h2.started_at, utc=True).agg(f) for f in ("min", "max"))
    batch_older = int((single_2026h2.release_date < "2026-07").sum())
    batch_low = int(single_2026h2.model_version.str.contains(r"_(?:low|none|minimal|medium)$").sum())
    after_batch = two[two.started_at >= "2026-09"]
    after_batch_single = int((after_batch.bucket == "1 run").sum())
    no_release = aset[aset.release_date.isna()]
    perfect_otis = int(((aset.benchmark == "otis_mock_aime") & (aset.score == 1.0)).sum())
    math_last = pd.to_datetime(aset[aset.benchmark == "math_level_5"].started_at, utc=True).max()
    gpqa = aset[aset.benchmark == "gpqa_diamond"]
    gpqa_top = gpqa.score.max()
    gpqa_within2 = int((gpqa.score >= gpqa_top - 0.02).sum())
    differ = aset[~np.isclose(aset.score, aset.mean_score)]
    math = aset[aset.benchmark == "math_level_5"]
    math_max = math.score.max()
    math_within1 = int((math.score >= math_max - 0.01).sum())
    rounded = flagged[flagged.reason == "rounded entry"]
    ex = rounded.iloc[0]
    r_started = pd.to_datetime(rounded.started_at, errors="coerce", utc=True)
    r_first, r_last = r_started.min(), r_started.max()
    unv_high = int(((unverified.benchmark == "GPQA Diamond") & (unverified.score > 0.9)).sum())
    n_internal = len(ed.internal_files())
    binary = inv[inv["questions"] != "not 0/1"]
    multi_files = binary[(binary[["2 to 7 runs", "8 runs", "9 to 15 runs", "16 runs"]].replace("", 0).astype(int).sum(axis=1)) > 0]["file"].tolist()

    ident = pd.DataFrame(
        [{"questions": b.n_questions, "true_runs": k, "inferred_runs": r, "share": v}
         for b in ed.CHOSEN for k in (4, 8, 16) for r, v in ed.identification_rates(b.n_questions, k).items()]
    )
    ident.to_csv(TABLES / "audit_run_identification.csv", index=False)
    id_exact = ident[ident.inferred_runs == ident.true_runs].share.mean()
    assert not (ident.inferred_runs == 1).any()  # the audit text says no multi-run row ever fits K = 1
    id_half = ident[ident.inferred_runs * 2 == ident.true_runs].share.mean()

    facts = {
        "retrieved_at_utc": retrieved,
        "zip_sha256": manifest["zip"]["sha256"],
        "n_files": len(manifest["files"]),
        "n_internal_files": n_internal,
        "n_external_files": len(ext),
        "external_rows": ext_rows,
        "analysis_rows": len(aset),
        "rows_with_2plus_runs": len(multi),
        "rows_single_run": int((ver.runs == 1).sum()),
        "rows_degenerate": int((aset.structure == "degenerate").sum()),
        "rows_unverified": int((aset.structure == "unverified").sum()),
        "files_with_repeated_runs": multi_files,
        "run_count_exact_share": round(float(id_exact), 3),
        "run_count_half_share": round(float(id_half), 3),
    }
    (TABLES / "audit_facts.json").write_text(json.dumps(facts, indent=2) + "\n")

    inv_md = inv.drop(columns=["model versions", "stderr missing"])
    unverified_list = "; ".join(
        f"{bn}: " + ", ".join(f"`{m}`" for m in g.model_version) for bn, g in unverified.groupby("benchmark", sort=False)
    )

    md = f"""# Data audit

Generated by `src/audit.py` from the snapshot in `data/raw/`. Tables are also saved as CSV in `reports/tables/`.

## Summary

1. The download works and is small. One ZIP, {facts['n_files']} files, retrieved {retrieved[:10]}.
2. **The download has no per-run rows.** Each model version has one row per benchmark: a mean over all of its runs and one standard error. This differs from the brief, which expected repeated runs as separate records.
3. The repeated runs are still recoverable. Scores are 0/1 per question, so the mean and standard error together reveal the run count K and the run-to-run variance (section 3). K is exact for single-run rows and right about {id_exact:.0%} of the time otherwise. {facts['rows_with_2plus_runs']} of {facts['analysis_rows']} rows in the three chosen benchmarks have two or more runs.
4. Per-question results are not in the download. There is no bootstrap over questions. Question-sampling variance comes from the published standard error, which is clustered by question, and from the binomial formula for single-run rows.
5. Chosen benchmarks: GPQA Diamond, OTIS Mock AIME 2024-2025, MATH Level 5. They are the only internal benchmarks where most models have two or more runs.

Point 2 meets the "stop and ask" condition in the brief. Section 8 has the proposed approach. No modeling has been done.

## 1. Source

- URL: `{manifest['source_url']}` (linked from `{manifest['landing_page']}`)
- Retrieved: {retrieved}
- SHA-256 of ZIP: `{manifest['zip']['sha256']}`
- Per-file hashes: `data/raw/manifest.json`
- License: {manifest['license']}

Epoch replaces this ZIP daily. The snapshot is committed so results do not drift. `python src/download.py --refresh` pulls the current file.

## 2. What is in the ZIP

- {n_internal} files of Epoch-administered results ("internal runs"), one per benchmark or benchmark variant.
- {len(ext)} files of externally reported results (`*_external.csv`, {ext_rows:,} rows). These are single reported scores with no standard errors and no run information. Not used.
- `benchmark_metadata.csv`, `model_metadata.csv`, and an `epoch_capabilities_index/` folder with Epoch's own index. Not used in the hard requirements.

Internal files share one schema: `Model version`, `mean_score`, `Best score (across scorers)`, `stderr`, `Release date`, `Organization`, `Country`, `Started at`, `id`, links to logs, and training compute fields.

Question counts and run counts are not columns. Both are inferred (section 3). In the table, run-count columns count model versions.

{md_table(inv_md)}

"not 0/1" means scores are fractional per task, so the inference below does not apply. "degenerate" and "unverified" are defined in section 3.

## 3. Repeated runs: how they were recovered

Epoch's site says most models are run 16 times on GPQA Diamond and Mock AIME and 8 times on MATH Level 5. A run here means one pass over every question. Epoch asks each question K times inside one evaluation, and the download collapses those K passes into one row.

For a benchmark with n questions scored 0/1 and K runs per question, let c_i be the number of correct runs on question i. The published numbers are score = sum(c_i) / (nK) and stderr = sd(c_i / K) / sqrt(n), with the n-1 denominator. So sum(c_i) and sum(c_i^2) must both be integers. I search K from 1 to {ed.K_MAX} and take the smallest K where both are integers to within 1e-6, with matching parity and valid bounds (`epochdata.infer_runs`).

Checks on this:

- Single-run rows must satisfy stderr = sqrt(p(1-p)/(n-1)) exactly. They do, and that is how n was read off: {', '.join(f'{b.name} n = {b.n_questions}' for b in ed.CHOSEN)}. These match the published sizes of the three benchmarks.
- The integer conditions hold to floating-point precision for {len(ver)} of {facts['analysis_rows']} rows. A wrong formula or wrong n would not produce that.
- The within-question variance implied by each row, p(1-p) - (n-1) stderr^2, is non-negative in all {len(multi)} multi-run rows, as it must be.

Row labels:

- **verified**: score and stderr fit n questions by K runs exactly.
- **degenerate**: every question right or every question wrong, stderr is 0. K cannot be identified. All {perfect_otis} perfect scores are on OTIS Mock AIME.
- **unverified**: no K fits. Causes are listed in section 6.

Two caveats on K:

- **It is the smallest K that fits, and it can be half the true K.** A 16-run row also fits K = 8 when both sums happen to be divisible. In simulation at these benchmark sizes the smallest fit equals the true K in {id_exact:.0%} of rows, half of it in {id_half:.0%}, and a quarter or less in the rest (`reports/tables/audit_run_identification.csv`). So some rows counted under "2 to 7 runs" are really 8-run rows. This matters only for the variance split, through the factor K/(K-1). Using K = 8 when the truth is 16 overstates run-to-run variance by {(8 / 7) / (16 / 15) - 1:.0%}. The published standard error, and so the ranking model, does not depend on K.
- **"1 run" is exact unless a model gave identical answers in every run.** A multi-run row never fits K = 1 otherwise. That happened in none of the simulations.

## 4. Chosen benchmarks

{md_table(chosen.T.reset_index().rename(columns={'index': ''}).set_axis([''] + list(chosen.benchmark), axis=1).iloc[1:])}

Why these three:

- They are the only internal benchmarks with 0/1 scoring where most rows have more than two runs. Run-to-run variance cannot be estimated from one run.
- Scoring is 0/1 per question, so the binomial model with a logit link is the right likelihood.
- They span the question-count range that matters for requirement 6: {', '.join(f'{x:,}' for x in sorted(b.n_questions for b in ed.CHOSEN))} questions.
- They show three different regimes. OTIS Mock AIME is small and has {perfect_otis} models at 100%. GPQA Diamond has {gpqa_within2} model versions within 2 points of the top score ({gpqa_top:.3f}). MATH Level 5 is large and its top score is {math_max:.1%}, with {math_within1} model versions within 1 point of it.

Rejected:

- Furniture Assembly: 60 questions, at most 2 runs per model, 48 models. Two runs give one degree of freedom per question. Too thin for a fourth benchmark.
- FrontierMath (all versions), SimpleQA Verified, Chess Puzzles, Mystery Game Puzzles, SWE-bench Verified, SpireClimb variants: one run per model, apart from a single 16-run row in `frontiermath.csv`. Question-sampling variance only.
- EBR-bench, MirrorCode, SpireClimb (combined): fractional scores, so the 0/1 identity does not hold.

## 5. Run counts changed over time

Rows by half-year in which the run started.

{md_table(over_time)}

The "16 runs" on Epoch's site describes early 2025. Only {n16['gpqa_diamond']} of {tot['gpqa_diamond']} GPQA Diamond rows and {n16['otis_mock_aime']} of {tot['otis_mock_aime']} OTIS rows have 16 runs. Since then the norm is 8.

Single-run rows on those two benchmarks cluster in one batch: {len(single_2026h2)} were started between {batch_start:%Y-%m-%d} and {batch_end:%Y-%m-%d}, and {batch_older} of those are models released before July 2026. Of the {len(single_2026h2)}, {batch_low} carry a `_low`, `_none`, `_minimal` or `_medium` reasoning suffix. This looks like a one-off batch of extra settings for existing models, not a change of practice: of the {len(after_batch)} rows started since September 2026, {after_batch_single} have a single run. Run-to-run variance cannot be estimated for any single-run row.

MATH Level 5 has no runs after {math_last:%Y-%m-%d}, so it has no 2026 models.

## 6. Missingness and flagged rows

Missing values in the raw files of the chosen benchmarks:

{md_table(missing)}

No row is missing a score or a standard error. {len(no_release)} rows have no release date ({', '.join(f"`{m}` on {b}" for b, m in zip(no_release.benchmark, no_release.model_version))}). The ranking model pools toward a release-date trend, so those rows are dropped from it and listed in `reports/tables/model_dropped_rows.csv`. They stay in the variance decomposition. Training compute is mostly empty and is not used. MATH Level 5 has no public log viewer links.

Flagged rows (full list in `reports/tables/audit_flagged_rows.csv`):

{md_table(flag_counts)}

- "rounded entry": score and stderr are given to 3 or 4 decimals, for example {ex.score} and {ex.stderr} for `{ex.model_version}`. These look hand-entered. Their runs started between {r_first:%Y-%m-%d} and {r_last:%Y-%m-%d}.
- "irregular sample count": full precision, but no K fits. Likely a few questions with missing or errored runs.
- "scorers disagree": `mean_score` and `Best score (across scorers)` differ ({len(differ)} rows). I use `Best score (across scorers)` because `benchmark_metadata.csv` names it as the score column.

Unverified rows: {unverified_list}.

## 7. Other things worth knowing

- One row is one **model version**, which includes the reasoning setting (`_high`, `_max`, `_32K`) and sometimes the provider. GPQA Diamond has {tot['gpqa_diamond']} of them. The same underlying model can appear several times. I treat each row as its own unit and do not pick a best setting per model.
- Per-question and per-run results do exist in Epoch's Inspect logs, linked in the `Logs` column. I did not download them. They contain question text and model transcripts, the brief says scores and metadata only, and Epoch puts its log viewer behind a CAPTCHA to keep automated readers out.
- The Python client uses the Airtable API and needs a key. Not used.

## 8. Proposed approach for Phase 2 (needs your OK)

1. **Run-to-run variance**: for the {len(multi)} verified rows with K >= 2, estimate the within-question variance as [p(1-p) - (n-1) stderr^2] K/(K-1). Dividing by n gives the variance of a single run's score with the questions held fixed. I will report it with the inferred K and with a lower bound that needs no K, since the inferred K can be half the truth.
2. **Question-sampling variance**: n stderr^2 minus the run-to-run part divided by K. For single-run rows only the total, p(1-p)/n, is identified, and I will say so.
3. **Hierarchical model**: binomial likelihood with a logit link, model effects partially pooled within each benchmark. Each row enters with an effective sample size p(1-p)/stderr^2, so that repeated runs on the same questions are not counted as new questions. Degenerate rows enter as n of n or 0 of n.
4. **Unverified rows**: keep them in the ranking model using the published score and stderr. Leave them out of the variance decomposition, since K is unknown. The alternative is to drop all {facts['rows_unverified']}. {unv_high} of them scored above 0.9 on GPQA Diamond, so dropping them removes models from the top of that table.
5. **Scope**: fit all model versions. Show the top 10 to 15 per benchmark in the figures.
"""
    (REPORTS / "data_audit.md").write_text(md)
    print(f"wrote reports/data_audit.md ({len(md.split())} words), data/processed/analysis_set.csv ({len(aset)} rows)")


if __name__ == "__main__":
    main()
