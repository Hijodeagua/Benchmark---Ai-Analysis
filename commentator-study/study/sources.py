"""Network pulls. Each returns plain DataFrames; nothing here applies study rules."""
import io
import json
import os
import time
import zipfile
from datetime import date, timedelta
from pathlib import PurePosixPath

import pandas as pd
import requests

from study import config as C

ARENA_COLS = ["model_name", "organization", "license", "rating", "rating_lower", "rating_upper",
              "category", "leaderboard_publish_date"]


class SourceError(RuntimeError):
    pass


def _get(url, headers=None, params=None) -> bytes:
    h = {"User-Agent": C.USER_AGENT, **(headers or {})}
    for attempt in range(4):
        try:
            r = requests.get(url, headers=h, params=params, timeout=C.HTTP_TIMEOUT)
        except requests.RequestException as e:
            err = str(e)
        else:
            if r.status_code == 200:
                return r.content
            err = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        time.sleep(2 ** attempt)
    raise SourceError(f"{url}: {err}")


def fetch_arena(notes: list[str]) -> pd.DataFrame:
    """Every published leaderboard for the configs we use, one row per model per date."""
    wanted = {}
    for config, category in C.ARENA_FEEDS.values():
        wanted.setdefault(config, set()).add(category)
    frames = []
    for config, cats in wanted.items():
        try:
            urls = json.loads(_get(C.ARENA_PARQUET_API.format(config=config)))
            df = pd.concat([pd.read_parquet(io.BytesIO(_get(u))) for u in urls], ignore_index=True)
        except (SourceError, ValueError) as e:
            if config in C.ARENA_OPTIONAL_CONFIGS:
                notes.append(f"arena/{config}: not available ({e})")
                continue
            raise
        if "rating" not in df.columns:
            df = df.rename(columns=C.ARENA_RENAMES)
        missing = set(ARENA_COLS) - set(df.columns)
        if missing:
            raise SourceError(f"arena/{config}: missing columns {sorted(missing)}; have {sorted(df.columns)}")
        df = df[ARENA_COLS].copy()
        df["category"] = df["category"].astype(str).str.strip().str.lower()
        notes.append(f"arena/{config}: {len(df)} rows, categories {sorted(df['category'].unique())}")
        df = df[df["category"].isin(cats)]
        df["config"] = config
        df["date"] = pd.to_datetime(df["leaderboard_publish_date"]).dt.strftime("%Y-%m-%d")
        frames.append(df.drop(columns=["leaderboard_publish_date"]))
    out = pd.concat(frames, ignore_index=True)
    notes.append(f"arena: {out['date'].nunique()} leaderboard dates, {out['date'].min()} to {out['date'].max()}")
    return out


def fetch_epoch(notes: list[str]) -> dict[str, pd.DataFrame]:
    """Epoch-run benchmark tables keyed by feed id, with normalised columns."""
    try:
        blob = _get(C.EPOCH_ZIP)
    except SourceError as e:
        notes.append(f"epoch: not available ({e})")
        return {}
    tables = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            if name.lower().endswith(".csv"):
                tables[PurePosixPath(name).name] = pd.read_csv(io.BytesIO(z.read(name)))
    notes.append(f"epoch: files {sorted(tables)}")
    return normalize_epoch(tables, notes)


def normalize_epoch(tables: dict[str, pd.DataFrame], notes: list[str]) -> dict[str, pd.DataFrame]:
    out = {}
    for feed, pattern in C.EPOCH_FEEDS.items():
        names = sorted(n for n in tables if pattern in n.lower() and "_external" not in n.lower())
        if not names:
            notes.append(f"{feed}: no Epoch-run file matching '{pattern}'")
            continue
        df = tables[names[0]]
        notes.append(f"{feed}: {names[0]} columns {list(df.columns)}")
        if "eci" in df.columns and "Model" in df.columns:  # Capabilities Index file has its own layout
            df = df.rename(columns={"Model": "Model version", "eci": "Score", "date": "Release date"})
            if {"eci_ci_low", "eci_ci_high"} <= set(df.columns):
                df["stderr"] = (pd.to_numeric(df["eci_ci_high"], errors="coerce")
                                - pd.to_numeric(df["eci_ci_low"], errors="coerce")) / (2 * 1.96)
        score = next((c for c in C.EPOCH_SCORE_COLS if c in df.columns), None)
        if score is None or "Model version" not in df.columns:
            notes.append(f"{feed}: skipped, no usable score or model column")
            continue
        se = next((c for c in C.EPOCH_SE_COLS if c in df.columns), None)
        o = pd.DataFrame({
            "model_name": df["Model version"].astype(str),
            "score": pd.to_numeric(df[score], errors="coerce"),
            "se": pd.to_numeric(df[se], errors="coerce") if se else float("nan"),
            "release_date": df["Release date"].astype(str).str.slice(0, 10) if "Release date" in df.columns else None,
            "run_date": df["Started at"].astype(str).str.slice(0, 10) if "Started at" in df.columns else None,
        }).dropna(subset=["score"])
        out[feed] = o
    return out


def fetch_openrouter(notes: list[str], today: str) -> pd.DataFrame | None:
    """Daily token totals for the top 50 models. Returns None when no key is set."""
    key = os.environ.get(C.OPENROUTER_KEY_ENV, "").strip()
    if not key:
        notes.append("openrouter: no API key set, adoption outcomes skipped")
        return None
    rows, start, end = [], date.fromisoformat(C.OPENROUTER_FLOOR), date.fromisoformat(today) - timedelta(days=1)
    try:
        while start <= end:
            stop = min(start + timedelta(days=59), end)
            body = json.loads(_get(C.OPENROUTER_DAILY, headers={"Authorization": f"Bearer {key}"},
                                   params={"start_date": start.isoformat(), "end_date": stop.isoformat(), "period": "day"}))
            rows.extend(body.get("data", []))
            start = stop + timedelta(days=1)
            time.sleep(2.5)  # stay under 30 requests a minute
    except SourceError as e:
        notes.append(f"openrouter: pull failed ({e}), adoption outcomes skipped")
        return None
    df = pd.DataFrame(rows, columns=["date", "model_permaslug", "total_tokens"])
    df["total_tokens"] = pd.to_numeric(df["total_tokens"], errors="coerce").fillna(0)
    notes.append(f"openrouter: {len(df)} rows, {df['date'].min()} to {df['date'].max()}")
    return df
