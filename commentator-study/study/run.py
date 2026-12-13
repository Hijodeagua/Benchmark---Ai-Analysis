"""Phase 2 run: pull sources, build the launch registry and day-90 outcomes, write a coverage report.

    python -m study.run            # live pull
    python -m study.run --today 2026-12-12
"""
import argparse
from datetime import datetime, timezone

import pandas as pd

from study import config as C
from study import launches as L
from study import outcomes as O
from study import sources as S
from study.names import Registry


def coverage_report(launches, outcomes, tiers, adoption, top_labs, notes, today) -> tuple[str, bool]:
    bf = launches[launches["arm"] == "backfill"]
    due = bf[bf["outcome_due"]]
    lines = [f"# Phase 2 coverage report", "", f"Run date: {today}.", "",
             "## Launches", "",
             f"- Included launches: {len(launches)} ({len(bf)} backfill, {len(launches) - len(bf)} prospective).",
             f"- Backfill launches whose day 90 has passed: {len(due)}.",
             f"- Release date from the tracker registry: {(launches['release_date_source'] == 'registry').sum()}; "
             f"from first Arena appearance: {(launches['release_date_source'] == 'arena_first_seen').sum()}.",
             f"- By class (name heuristic, not yet reviewed): {launches['class'].value_counts().to_dict()}.",
             f"- By release year: {launches['release_date'].str.slice(0, 4).value_counts().sort_index().to_dict()}.",
             "", "## Day-90 coverage by domain (overall scope, backfill launches with day 90 passed)", "",
             "| Domain | Snapshot available | Model rated in primary | Model rated in any source | Stale snapshot | Contested |",
             "| --- | --- | --- | --- | --- | --- |"]
    go = len(due) > 0
    gaps = []
    n = max(len(due), 1)
    for domain, spec in C.DOMAINS.items():
        scope = spec.get("filter") or "overall"
        t = tiers[(tiers["domain"] == domain) & (tiers["scope"] == scope)] if len(tiers) else tiers
        have = t[t["primary_tier"].notna() | t["secondary_tier"].notna()] if len(t) else t
        rated_p = int(t["primary_rated"].sum()) if len(t) else 0
        rated_any = int((t["primary_rated"] | t["secondary_rated"]).sum()) if len(t) else 0
        lines.append(f"| {domain} | {len(have)}/{len(due)} ({len(have) / n:.0%}) | {rated_p} | {rated_any} | "
                     f"{int(t['stale_snapshot'].sum()) if len(t) else 0} | {int(t['contested'].sum()) if len(t) else 0} |")
        if len(have) < len(due):
            partial = domain in C.PARTIAL_DOMAINS
            go = go and partial
            missing = due[~due["launch_id"].isin(have["launch_id"] if len(have) else [])]
            gaps.append(f"{domain}: no source had results yet for {len(missing)} launches released "
                        f"{missing['release_date'].min()} to {missing['release_date'].max()}"
                        + (" (accepted under amendment A9: those claims stay unscored)" if partial else ""))
    lines += ["", f"Unscored domains (no open dated source yet): {', '.join(C.UNSCORED_DOMAINS)}.", "",
              "## Adoption (OpenRouter)", ""]
    if adoption is None:
        lines.append("Skipped: no `OPENROUTER_API_KEY` secret, or the pull failed. T5 claims stay unscored.")
    else:
        a = adoption[adoption["top10"].notna()]
        lines.append(f"Scored {len(a)}/{len(due)} launches; {int(a['top10'].sum())} were in the top 10; "
                     f"{int(a['matched_slug'].sum())} matched an OpenRouter slug.")
    lines += ["", "## Go / no-go", "",
              "Rule: every backfill launch has a day-90 tier in at least one source per domain.", "",
              f"Result: **{'GO' if go else 'NO-GO'}**.", ""] + [f"- {x}" for x in gaps] + ["", "## Source notes", ""] + [f"- {x}" for x in notes]
    return "\n".join(lines) + "\n", go


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    args = ap.parse_args(argv)
    notes: list[str] = []
    reg = Registry()
    overrides = L.load_overrides(C.DATA / "launch_overrides.csv")
    arena = L.apply_merges(L.tag_arena(S.fetch_arena(notes), reg), overrides)
    epoch = S.fetch_epoch(notes)
    daily = S.fetch_openrouter(notes, args.today)

    launches = L.apply_overrides(L.build(arena, reg, args.today), overrides, args.today)
    if overrides is not None:
        unreviewed = int((~launches["class_reviewed"]).sum())
        notes.append(f"overrides: {len(overrides)} reviewed rows applied; {unreviewed} launches not yet reviewed")
    outcomes = O.compute(launches, arena, epoch, reg)
    tiers = O.domain_tiers(outcomes) if len(outcomes) else pd.DataFrame()
    adoption = O.adoption(launches, daily) if daily is not None and len(daily) else None
    labs = L.top_labs(arena)

    C.DATA.mkdir(exist_ok=True)
    C.REPORTS.mkdir(exist_ok=True)
    launches.to_csv(C.DATA / "launches.csv", index=False)
    outcomes.to_csv(C.DATA / "outcomes_day90.csv", index=False)
    tiers.to_csv(C.DATA / "domain_tiers_day90.csv", index=False)
    labs.to_csv(C.DATA / "top_labs_by_date.csv", index=False)
    if adoption is not None:
        adoption.to_csv(C.DATA / "adoption_day90.csv", index=False)
        daily.to_csv(C.DATA / "openrouter_daily.csv.gz", index=False)
    report, go = coverage_report(launches, outcomes, tiers, adoption, labs, notes, args.today)
    (C.REPORTS / "phase2_coverage.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
