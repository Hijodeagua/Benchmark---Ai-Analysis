"""LMArena leaderboard dataset (Hugging Face, CC BY 4.0).

Reads the `full` split of each configured subset as parquet via the Hugging
Face parquet API: no scraping, no `datasets` dependency.
"""
import io
import json
import math

import pandas as pd

from pipeline.config import ARENA_CATEGORY_ALIASES, CI95_Z, SOURCES
from pipeline.sources import SchemaChanged, SourceUnavailable
from pipeline.sources.http import Fetcher, now_iso

STANDARD_COLS = {"model_name", "organization", "license", "rating", "rating_lower",
                 "rating_upper", "category", "leaderboard_publish_date"}
AGENT_COLS = {"model_name", "organization", "license", "score", "score_ci_lower",
              "score_ci_upper", "category", "leaderboard_publish_date"}

PROPRIETARY = {"proprietary", "closed", "", "none", "nan"}


def is_open(license_value) -> bool | None:
    if license_value is None or (isinstance(license_value, float) and math.isnan(license_value)):
        return None
    return str(license_value).strip().lower() not in PROPRIETARY


def _load_config(f: Fetcher, config: str, split: str) -> pd.DataFrame:
    cfg = SOURCES["arena"]
    urls = json.loads(f.get(cfg["parquet_api"].format(config=config, split=split)))
    if not isinstance(urls, list) or not urls:
        raise SchemaChanged(f"arena/{config}: parquet listing returned no files")
    frames = [pd.read_parquet(io.BytesIO(f.get(u))) for u in urls]
    return pd.concat(frames, ignore_index=True)


HISTORY_TOP_LABS = 10


def aggregate_history(sub: pd.DataFrame) -> dict:
    """Best rating per month, split by lab and by open/closed weights.

    Uses the last leaderboard published in each month. Labs are limited to the
    ten with the highest rating on the latest leaderboard so the nightly cache
    and snapshots stay small (all labs are still in the tier tables).
    """
    sub = sub.assign(weights=sub["license"].map(lambda v: "open" if is_open(v) else "closed"),
                     month=sub["date"].str.slice(0, 7))
    last = sub.groupby("month")["date"].max()
    sub = sub[sub["date"].isin(set(last))]
    latest = sub[sub["date"] == sub["date"].max()]
    top_labs = list(latest.groupby("organization")["rating"].max().sort_values(ascending=False).index[:HISTORY_TOP_LABS])
    out = {}
    for key, col, frame in (("by_lab", "organization", sub[sub["organization"].isin(top_labs)]),
                            ("by_weights", "weights", sub)):
        idx = frame.groupby(["date", col])["rating"].idxmax()
        best = frame.loc[idx, ["date", col, "rating", "model_name"]]
        out[key] = [{"date": d, "group": str(g), "best": round(float(r), 2), "model": str(m)}
                    for d, g, r, m in best.sort_values(["date", col]).itertuples(index=False)]
    return out


def normalize_frame(df: pd.DataFrame, config: str) -> tuple[dict, dict, list]:
    """Turn one subset into feeds (latest date per category) and history."""
    agent = config.startswith("agent")
    need = AGENT_COLS if agent else STANDARD_COLS
    missing = need - set(df.columns)
    if missing:
        raise SchemaChanged(f"arena/{config}: missing columns {sorted(missing)}; have {sorted(df.columns)}")
    if agent:
        df = df.rename(columns={"score": "rating", "score_ci_lower": "rating_lower",
                                "score_ci_upper": "rating_upper", "observation_count": "vote_count"})
    df = df.copy()
    df["category"] = df["category"].astype(str).str.strip().str.lower()
    df["date"] = pd.to_datetime(df["leaderboard_publish_date"]).dt.strftime("%Y-%m-%d")
    categories = sorted(df["category"].unique())

    feeds, history = {}, {}
    for canon, aliases in ARENA_CATEGORY_ALIASES.items():
        cat = next((a for a in aliases if a in categories), None)
        if cat is None:
            continue
        sub = df[df["category"] == cat]
        feed_id = f"arena:{config}:{canon}"
        latest = sub[sub["date"] == sub["date"].max()]
        rows = []
        for r in latest.itertuples(index=False):
            var = getattr(r, "variance", None)
            if var is not None and not pd.isna(var) and var > 0:
                se = math.sqrt(float(var))
            else:
                se = (float(r.rating_upper) - float(r.rating_lower)) / (2 * CI95_Z)
            rows.append({"name": str(r.model_name), "score": float(r.rating), "se": se,
                         "lab": str(r.organization), "open_weights": is_open(r.license),
                         "n": int(r.vote_count) if hasattr(r, "vote_count") and not pd.isna(r.vote_count) else None})
        feeds[feed_id] = rows
        history[feed_id] = aggregate_history(sub)
    return feeds, history, categories


def fetch() -> dict:
    f = Fetcher()
    feeds, history, notes, dates = {}, {}, [], []
    for config in SOURCES["arena"]["configs"]:
        df = _load_config(f, config, "full")
        fe, hi, cats = normalize_frame(df, config)
        if not fe:
            raise SchemaChanged(f"arena/{config}: none of the expected categories found; have {cats}")
        notes.append(f"{config}: categories {cats}")
        feeds.update(fe)
        history.update(hi)
        dates.append(pd.to_datetime(df["leaderboard_publish_date"]).max().strftime("%Y-%m-%d"))
    meta = []
    seen = set()
    for rows in feeds.values():
        for r in rows:
            if r["name"] not in seen:
                seen.add(r["name"])
                meta.append({"name": r["name"], "lab": r["lab"], "open_weights": r["open_weights"]})
    return {"source": "arena", "retrieved_at": now_iso(), "sha256": f.sha256,
            "data_as_of": max(dates) if dates else None,
            "feeds": feeds, "history": history, "meta": meta, "notes": notes}
