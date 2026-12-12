"""Epoch AI Benchmarking Hub ZIP (CC BY 4.0).

Only Epoch-run evaluations are used: files without the `_external` suffix,
which carry a `stderr` column. Model metadata (release date, organization,
accessibility, model group) comes from `model_metadata.csv`.

Feeds
- epoch:swe_bench_verified  -> swe_bench_verified.csv
- epoch:agentic             -> mirrorcode.csv (long-horizon agentic coding)
"""
import io
import math
import zipfile
from pathlib import PurePosixPath

import pandas as pd

from pipeline.config import EPOCH_FEEDS, SOURCES
from pipeline.sources import SchemaChanged
from pipeline.sources.http import Fetcher, now_iso

BENCH_COLS = {"Model version", "Best score (across scorers)", "stderr", "Release date", "Organization"}
META_COLS = {"model_version", "model_group", "date", "display_name", "organization", "accessibility"}


def open_from_access(v) -> bool | None:
    s = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v).lower()
    if s.startswith("open weights"):
        return True
    if s in ("api access", "hosted access (no api)", "unreleased", "limited access"):
        return False
    return None


def _num(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def read_zip(blob: bytes) -> dict[str, pd.DataFrame]:
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            if name.lower().endswith(".csv") and "/" not in name.strip("/"):
                out[PurePosixPath(name).name] = pd.read_csv(io.BytesIO(z.read(name)))
    return out


def normalize(tables: dict[str, pd.DataFrame]) -> dict:
    if "model_metadata.csv" not in tables:
        raise SchemaChanged(f"epoch: model_metadata.csv missing; files {sorted(tables)}")
    md = tables["model_metadata.csv"]
    missing = META_COLS - set(md.columns)
    if missing:
        raise SchemaChanged(f"epoch/model_metadata.csv: missing {sorted(missing)}")

    version_meta = {}
    groups = {}
    for r in md.to_dict("records"):
        mv = r.get("model_version")
        if not isinstance(mv, str) or not mv.strip():
            continue
        group = r.get("model_group") if isinstance(r.get("model_group"), str) and r["model_group"].strip() else mv
        org = str(r.get("organization") or "").split(",")[0].strip() if isinstance(r.get("organization"), str) else ""
        rec = {"group": group, "lab": org,
               "release_date": str(r["date"])[:10] if isinstance(r.get("date"), str) else None,
               "open_weights": open_from_access(r.get("accessibility"))}
        version_meta[mv] = rec
        g = groups.setdefault(group, {"name": group, "lab": org, "release_date": rec["release_date"],
                                      "open_weights": rec["open_weights"], "aliases": []})
        g["aliases"].append(mv)
        if isinstance(r.get("display_name"), str) and r["display_name"].strip():
            g["aliases"].append(r["display_name"].strip())
        if rec["release_date"] and (not g["release_date"] or rec["release_date"] < g["release_date"]):
            g["release_date"] = rec["release_date"]
        if g["open_weights"] is None:
            g["open_weights"] = rec["open_weights"]

    feeds, notes = {}, []
    for feed_id, fname in EPOCH_FEEDS.items():
        if fname not in tables:
            notes.append(f"{feed_id}: {fname} not in ZIP")
            continue
        df = tables[fname]
        missing = BENCH_COLS - set(df.columns)
        if missing:
            raise SchemaChanged(f"epoch/{fname}: missing {sorted(missing)}")
        rows = []
        for r in df.to_dict("records"):
            score = _num(r["Best score (across scorers)"])
            if score is None:
                continue
            mv = str(r["Model version"])
            vm = version_meta.get(mv, {})
            rows.append({"name": mv, "score": score, "se": _num(r["stderr"]),
                         "lab": vm.get("lab") or str(r.get("Organization") or "").split(",")[0].strip(),
                         "open_weights": vm.get("open_weights")})
            if mv not in version_meta:  # benchmark file knows a version the metadata lacks
                groups.setdefault(mv, {"name": mv, "lab": rows[-1]["lab"],
                                       "release_date": str(r.get("Release date"))[:10] if isinstance(r.get("Release date"), str) else None,
                                       "open_weights": None, "aliases": []})
        feeds[feed_id] = rows
        notes.append(f"{feed_id}: {fname}, {len(rows)} scored rows, stderr present")
    return {"feeds": feeds, "meta": list(groups.values()), "notes": notes}


def fetch(local_zip: str | None = None) -> dict:
    f = Fetcher()
    if local_zip:
        blob = open(local_zip, "rb").read()
        import hashlib
        sha = hashlib.sha256(blob).hexdigest()
    else:
        blob = f.get(SOURCES["epoch"]["download"])
        sha = f.sha256
    out = normalize(read_zip(blob))
    out.update({"source": "epoch", "retrieved_at": now_iso(), "sha256": sha,
                "data_as_of": max((m["release_date"] for m in out["meta"] if m.get("release_date")), default=None)})
    return out
