"""Launch registry (protocol section 4)."""
from datetime import date, timedelta

import pandas as pd

from study import config as C
from study.names import Registry, base_name, is_open, model_class


def feed_frame(arena: pd.DataFrame, feed: str) -> pd.DataFrame:
    config, category = C.ARENA_FEEDS[feed]
    return arena[(arena["config"] == config) & (arena["category"] == category)]


def tag_arena(arena: pd.DataFrame, reg: Registry) -> pd.DataFrame:
    """Add launch_id, open flag and per-leaderboard rank to the raw Arena rows."""
    names = {n: reg.launch_id("arena", n) for n in arena["model_name"].unique()}
    a = arena.copy()
    a["launch_id"] = a["model_name"].map(lambda n: names[n][0])
    a["in_registry"] = a["model_name"].map(lambda n: names[n][1])
    a["open"] = a["license"].map(is_open)
    a["lab"] = a["organization"].astype(str).str.strip().str.lower()
    a["rank"] = a.groupby(["config", "category", "date"])["rating"].rank(ascending=False, method="min")
    return a


def top_labs(arena: pd.DataFrame) -> pd.DataFrame:
    """Labs holding the top three Arena text spots on each leaderboard date (used by the baseline)."""
    t = feed_frame(arena, C.TEXT_OVERALL)
    t = t[t["rank"] <= 3]
    return (t.groupby("date")["lab"].agg(lambda s: "|".join(sorted(set(s)))).rename("top_labs").reset_index())


def build(arena: pd.DataFrame, reg: Registry, today: str) -> pd.DataFrame:
    """One row per launch that meets the inclusion rule, with its arm and class."""
    text = feed_frame(arena, C.TEXT_OVERALL)
    g = arena.groupby("launch_id")
    out = pd.DataFrame({
        "name": g["model_name"].first().map(base_name),
        "lab": g["lab"].agg(lambda s: s.mode().iat[0]),
        "open_weights": g["open"].max(),
        "first_seen_arena": g["date"].min(),
        "in_registry": g["in_registry"].max(),
        "variants": g["model_name"].nunique(),
    })
    out["name"] = [reg.display(i) or n for i, n in out["name"].items()]
    reg_dates = {i: reg.release_date(i) for i in out.index}
    out["release_date"] = [reg_dates[i] or f for i, f in out["first_seen_arena"].items()]
    out["release_date_source"] = ["registry" if reg_dates[i] else "arena_first_seen" for i in out.index]
    rel = pd.to_datetime(out["release_date"])
    out["first_seen_gap_days"] = (pd.to_datetime(out["first_seen_arena"]) - rel).dt.days

    # Inclusion: Arena text top 20, or top 10 of any category, at any point;
    # or a lab that held a top-3 text spot in the release year.
    out["best_text_rank"] = text.groupby("launch_id")["rank"].min().reindex(out.index)
    out["best_any_rank"] = g["rank"].min()
    top3 = text[text["rank"] <= 3].assign(year=lambda d: d["date"].str.slice(0, 4))
    lab_years = set(zip(top3["lab"], top3["year"]))
    out["top_lab_that_year"] = [(lab, d[:4]) in lab_years for lab, d in zip(out["lab"], out["release_date"])]
    out["included"] = (out["best_text_rank"] <= 20) | (out["best_any_rank"] <= 10) | out["top_lab_that_year"]

    day90 = rel + timedelta(days=C.OUTCOME_DAYS)
    out["day90"] = day90.dt.strftime("%Y-%m-%d")
    out["arm"] = "prospective"
    out.loc[out["release_date"] <= C.BACKFILL_END, "arm"] = "backfill"
    out.loc[out["release_date"] < C.BACKFILL_START, "arm"] = "before_window"
    out["outcome_due"] = out["day90"] <= today
    out["class"] = out["name"].map(model_class)
    out["class_reviewed"] = False
    out = out[out["included"] & (out["arm"] != "before_window")]
    cols = ["name", "lab", "release_date", "release_date_source", "first_seen_arena", "first_seen_gap_days",
            "day90", "arm", "outcome_due", "class", "class_reviewed", "open_weights", "in_registry", "variants",
            "best_text_rank", "best_any_rank", "top_lab_that_year"]
    return out[cols].sort_values(["release_date", "name"]).rename_axis("launch_id").reset_index()
