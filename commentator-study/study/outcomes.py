"""Day-90 tiers (protocol section 5.2, with the amendment's clarifications)."""
import math
from datetime import date, timedelta

import pandas as pd

from study import config as C
from study.launches import feed_frame
from study.names import Registry, base_name, slug


def arena_board(rows: pd.DataFrame) -> pd.DataFrame:
    """Rank one leaderboard by launch, not by entry.

    Each launch keeps its best entry (highest rating; effort and thinking variants
    count for their launch). Ranks and rank upper bounds are then computed among
    launches, so one lab's many variants do not push other models down the list.
    rank_ub = 1 + the number of other launches whose lower bound is above this
    launch's upper bound. Tier 1 = rank_ub of 1 (statistically tied for first).
    """
    import bisect
    best = rows.sort_values("rating", ascending=False).groupby("launch_id", as_index=False).first()
    best["rank"] = best["rating"].rank(ascending=False, method="min").astype(int)
    lowers = sorted(best["rating_lower"].tolist())
    n = len(lowers)
    best["rank_ub"] = best["rating_upper"].map(lambda u: 1 + n - bisect.bisect_right(lowers, u))
    best["score"] = best["rating"]
    best["tier"] = [tier(u == 1, k) for u, k in zip(best["rank_ub"], best["rank"])]
    return best[["launch_id", "score", "rank", "rank_ub", "tier"]]


def epoch_board(rows: pd.DataFrame) -> pd.DataFrame:
    """Tier 1 = within one standard error of the top score (standard error of the difference)."""
    r = rows.sort_values("score", ascending=False).groupby("launch_id", as_index=False).first()
    r["rank"] = r["score"].rank(ascending=False, method="min").astype(int)
    top = r.loc[r["score"].idxmax()]

    def tied(row):
        se = math.sqrt((0 if pd.isna(top["se"]) else top["se"]) ** 2 + (0 if pd.isna(row["se"]) else row["se"]) ** 2)
        return top["score"] - row["score"] <= se
    r["tier"] = [tier(tied(row), row["rank"]) for _, row in r.iterrows()]
    r["rank_ub"] = None
    return r[["launch_id", "score", "rank", "rank_ub", "tier"]]


def tier(tied_for_first: bool, rank: int) -> int:
    if tied_for_first:
        return 1
    return 2 if rank <= C.TIER2_TOP_N else 3


def _scope_filter(rows: pd.DataFrame, launch: dict, scope: str, classes: dict, opens: dict) -> pd.DataFrame:
    if scope == "open":
        return rows[rows["launch_id"].map(lambda i: bool(opens.get(i, False)))]
    if scope == "class":
        return rows[rows["launch_id"].map(lambda i: classes.get(i) == launch["class"])]
    return rows


def compute(launches: pd.DataFrame, arena: pd.DataFrame, epoch: dict[str, pd.DataFrame], reg: Registry) -> pd.DataFrame:
    """Long table: one row per launch x domain x feed x scope, for launches whose day 90 has passed."""
    classes = dict(zip(launches["launch_id"], launches["class"]))
    arena_open = arena.groupby("launch_id")["open"].max().to_dict()
    for i in arena["launch_id"].unique():
        classes.setdefault(i, None)
    feeds = {f: feed_frame(arena, f) for f in C.ARENA_FEEDS}
    feed_dates = {f: sorted(d["date"].unique()) for f, d in feeds.items()}
    ep = {}
    for f, df in epoch.items():
        e = df.copy()
        e["launch_id"] = e["model_name"].map(lambda n: reg.launch_id("epoch", n)[0])
        ok = lambda d: isinstance(d, str) and len(d) == 10 and d[:2] == "20"
        e["rel"] = [d if ok(d) else reg.release_date(i) for d, i in zip(e["release_date"], e["launch_id"])]
        # Known-by date: the evaluation's start date when Epoch gives one, else the release date.
        e["known"] = [r if ok(r) else d for r, d in zip(e["run_date"], e["rel"])]
        e["dated"] = [ok(r) for r in e["run_date"]]
        ep[f] = e

    rows = []
    for launch in launches[launches["outcome_due"] & (launches["arm"] == "backfill")].to_dict("records"):
        lid, day90 = launch["launch_id"], launch["day90"]
        for domain, spec in C.DOMAINS.items():
            scopes = [spec["filter"]] if spec.get("filter") else ["overall", "class"]
            for role in ("primary", "secondary"):
                for feed in spec[role]:
                    for scope in scopes:
                        rec = {"launch_id": lid, "domain": domain, "role": role, "feed": feed, "scope": scope,
                               "snapshot_date": None, "gap_days": None, "method": None, "n_models": 0,
                               "score": None, "rank": None, "rank_ub": None, "tier": None, "rated": False}
                        if feed in feeds:
                            dates = [d for d in feed_dates[feed] if d <= day90]
                            if dates:
                                snap = dates[-1]
                                board_rows = _scope_filter(feeds[feed][feeds[feed]["date"] == snap], launch, scope, classes, arena_open)
                                rec.update(snapshot_date=snap, method="arena_snapshot",
                                           gap_days=(date.fromisoformat(day90) - date.fromisoformat(snap)).days)
                                _fill(rec, arena_board(board_rows) if len(board_rows) else None, lid)
                        elif feed in ep:
                            e = ep[feed]
                            pool = e[e["known"].notna() & (e["known"] <= day90)]
                            pool = _scope_filter(pool, launch, scope, classes, arena_open)
                            if len(pool) == 0 and scope != "class":
                                rows.append(rec)  # the benchmark had no results yet at day 90
                                continue
                            rec.update(snapshot_date=day90, gap_days=0,
                                       method="epoch_run_dates" if e["dated"].all() else "epoch_reconstructed")
                            _fill(rec, epoch_board(pool) if len(pool) else None, lid)
                        rows.append(rec)
    return pd.DataFrame(rows)


def _fill(rec: dict, board: pd.DataFrame | None, lid: str) -> None:
    if board is None:
        return
    rec["n_models"] = len(board)
    hit = board[board["launch_id"] == lid]
    if len(hit):
        h = hit.iloc[0]
        rec.update(score=float(h["score"]), rank=int(h["rank"]), tier=int(h["tier"]), rated=True,
                   rank_ub=None if h["rank_ub"] is None or pd.isna(h["rank_ub"]) else int(h["rank_ub"]))
    else:
        rec["tier"] = 3  # a board exists and the model is not on it: tier 3, unrated


def domain_tiers(outcomes: pd.DataFrame) -> pd.DataFrame:
    """One row per launch x domain x scope. Where a role has several feeds, the worse rated tier is used."""
    out = []
    for (lid, domain, scope), g in outcomes.groupby(["launch_id", "domain", "scope"]):
        rec = {"launch_id": lid, "domain": domain, "scope": scope}
        for role in ("primary", "secondary"):
            r = g[(g["role"] == role) & g["snapshot_date"].notna() & (g["n_models"] > 0)]
            rated = r[r["rated"]]
            rec[f"{role}_tier"] = int(rated["tier"].max()) if len(rated) else (3 if len(r) else None)
            rec[f"{role}_rated"] = bool(len(rated))
            rec[f"{role}_feeds"] = "|".join(sorted(r["feed"]))
        stale = g[(g["role"] == "primary") & (g["gap_days"].fillna(0) > C.STALE_GAP_DAYS)]
        rec["stale_snapshot"] = bool(len(stale))
        p, s = rec["primary_tier"], rec["secondary_tier"]
        rec["contested"] = bool(p is not None and s is not None and rec["primary_rated"] and rec["secondary_rated"] and abs(p - s) > 1)
        out.append(rec)
    return pd.DataFrame(out)


def adoption(launches: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """T5 outcome: is the launch in the OpenRouter top 10 by tokens over the 7 days ending on day 90?"""
    d = daily[daily["model_permaslug"] != "other"].copy()
    d["key"] = d["model_permaslug"].map(lambda s: slug(base_name(str(s).split("/")[-1].split(":")[0])))
    keys = {lid: {slug(lid), slug(base_name(name))} for lid, name in zip(launches["launch_id"], launches["name"])}
    first, last = d["date"].min(), d["date"].max()
    out = []
    for launch in launches[launches["outcome_due"] & (launches["arm"] == "backfill")].to_dict("records"):
        end = launch["day90"]
        start = (date.fromisoformat(end) - timedelta(days=C.ADOPTION_WINDOW_DAYS - 1)).isoformat()
        rec = {"launch_id": launch["launch_id"], "window_start": start, "window_end": end,
               "tokens": None, "rank": None, "top10": None, "matched_slug": False}
        if start >= first and end <= last:
            w = d[(d["date"] >= start) & (d["date"] <= end)].groupby("key")["total_tokens"].sum().sort_values(ascending=False)
            hit = [k for k in w.index if k in keys[launch["launch_id"]]]
            if hit:
                rec.update(tokens=float(w[hit[0]]), rank=int(list(w.index).index(hit[0]) + 1), matched_slug=True)
                rec["top10"] = rec["rank"] <= C.ADOPTION_TOP_N
            else:
                rec["top10"] = False  # not in the daily top 50 at all during the window
        out.append(rec)
    return pd.DataFrame(out)
