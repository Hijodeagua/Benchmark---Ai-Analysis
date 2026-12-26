"""OpenRouter public dataset exports (CC BY 4.0).

Uses the benchmark-leaderboard export for tau2-bench (airline), which carries
a run-level standard deviation. The /api/v1/models pricing endpoint is behind
a config flag until the terms question in docs/sources.md is settled.
"""
import io
import json
import math

import pandas as pd

from pipeline.config import SOURCES
from pipeline.sources import SchemaChanged
from pipeline.sources.http import Fetcher, now_iso

LB_COLS = {"benchmark", "model_slug", "model_name", "accuracy", "accuracy_std_dev", "run_count", "total_questions"}


def normalize_leaderboard(df: pd.DataFrame) -> list[dict]:
    missing = LB_COLS - set(df.columns)
    if missing:
        raise SchemaChanged(f"openrouter/benchmark-leaderboard: missing {sorted(missing)}")
    sub = df[df["benchmark"].astype(str).str.contains("tau", case=False)
             & df["benchmark"].astype(str).str.contains("airline", case=False)]
    rows = {}
    for r in sub.to_dict("records"):
        n = int(r.get("run_count") or 0)
        p = float(r["accuracy"])
        q = float(r.get("total_questions") or 0) / n if n else 0.0  # total_questions is summed over runs
        sd = r.get("accuracy_std_dev")
        sd = 0.0 if sd is None or pd.isna(sd) else float(sd)  # null with a single run
        # question-sampling error (binomial over one run's tasks) plus run-to-run error
        se = math.sqrt(p * (1 - p) / q + sd * sd / n) if q > 0 else None
        rec = {"name": str(r["model_slug"]), "score": p, "se": se,
               "lab": str(r["model_slug"]).split("/")[0], "open_weights": None, "n": n,
               "display": str(r["model_name"])}
        # one row per model: the provider with the most runs
        if rec["name"] not in rows or rec["n"] > rows[rec["name"]]["n"]:
            rows[rec["name"]] = rec
    return list(rows.values())


def normalize_models(body: dict) -> list[dict]:
    if "data" not in body:
        raise SchemaChanged("openrouter/models: no 'data'")
    out = []
    for m in body["data"]:
        p = m.get("pricing") or {}
        try:
            inp, outp = float(p.get("prompt")) * 1e6, float(p.get("completion")) * 1e6
        except (TypeError, ValueError):
            continue
        if inp <= 0 and outp <= 0:
            continue
        out.append({"name": m["id"], "input": inp, "output": outp, "blended": (3 * inp + outp) / 4, "tps": None})
    return out


def fetch() -> dict:
    cfg = SOURCES["openrouter"]
    f = Fetcher()
    lb = normalize_leaderboard(pd.read_csv(io.BytesIO(f.get(cfg["benchmark_leaderboard"]))))
    feeds = {"openrouter:tau2_airline": lb}
    prices, notes = [], [f"tau2 airline: {len(lb)} models"]
    if cfg["use_models_endpoint"]:
        prices = normalize_models(json.loads(f.get(cfg["models_endpoint"])))
        feeds["openrouter:price"] = [{"name": p["name"], "score": p["blended"], "se": None,
                                      "lab": p["name"].split("/")[0], "open_weights": None} for p in prices]
    else:
        notes.append("models pricing endpoint disabled pending terms confirmation")
    meta = [{"name": r["name"], "lab": r["lab"], "aliases": [r["display"]]} for r in lb]
    return {"source": "openrouter", "retrieved_at": now_iso(), "sha256": f.sha256,
            "data_as_of": now_iso()[:10], "feeds": feeds, "prices": prices, "meta": meta, "notes": notes}
