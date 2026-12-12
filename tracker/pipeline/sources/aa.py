"""Artificial Analysis free Data API. Needs AA_API_KEY; skipped without it.

One batched pull per night (a handful of paginated requests, far under the
100/day free limit). Attribution to artificialanalysis.ai is required.
"""
import json
import os

from pipeline.config import SOURCES
from pipeline.sources import SchemaChanged, SourceSkipped
from pipeline.sources.http import Fetcher, now_iso

MAX_PAGES = 10


def normalize(models: list[dict]) -> dict:
    meta, prices, speed, blended = [], [], [], []
    for m in models:
        for k in ("name", "model_creator", "pricing"):
            if k not in m:
                raise SchemaChanged(f"aa: model record missing '{k}'; keys {sorted(m)}")
        name = m["name"]
        creator = (m.get("model_creator") or {}).get("name")
        lic = m.get("licensing") or {}
        meta.append({"name": name, "lab": creator, "release_date": m.get("release_date"),
                     "open_weights": lic.get("is_open_weights"),
                     "aliases": [x for x in (m.get("slug"), m.get("openrouter_api_id")) if x]})
        p = m.get("pricing") or {}
        perf = m.get("performance") or {}
        tps = (perf.get("output_tokens_per_second") or {}).get("median") if isinstance(
            perf.get("output_tokens_per_second"), dict) else perf.get("median_output_tokens_per_second")
        if tps is None:
            tps = (m.get("performance_v3") or {}).get("mean_output_tokens_per_second")
        prices.append({"name": name, "input": p.get("price_1m_input_tokens"),
                       "output": p.get("price_1m_output_tokens"),
                       "blended": p.get("price_1m_blended_3_to_1"), "tps": tps,
                       "intelligence_index": (m.get("evaluations") or {}).get("artificial_analysis_intelligence_index")})
        if p.get("price_1m_blended_3_to_1") is not None:
            blended.append({"name": name, "score": float(p["price_1m_blended_3_to_1"]), "se": None,
                            "lab": creator, "open_weights": lic.get("is_open_weights")})
        if tps:
            speed.append({"name": name, "score": float(tps), "se": None,
                          "lab": creator, "open_weights": lic.get("is_open_weights")})
    return {"meta": meta, "prices": prices,
            "feeds": {"aa:price_blended": blended, "aa:output_speed": speed}}


def fetch() -> dict:
    cfg = SOURCES["aa"]
    key = os.environ.get(cfg["key_env"], "").strip()
    if not key:
        raise SourceSkipped(f"{cfg['key_env']} not set; Artificial Analysis skipped")
    f = Fetcher()
    models, page = [], 1
    while page <= MAX_PAGES:
        body = json.loads(f.get(cfg["endpoint"], headers={"x-api-key": key}, params={"page": page}))
        if "data" not in body:
            raise SchemaChanged(f"aa: response has no 'data'; keys {sorted(body)}")
        models.extend(body["data"])
        if not (body.get("pagination") or {}).get("has_more"):
            break
        page += 1
    out = normalize(models)
    out.update({"source": "aa", "retrieved_at": now_iso(), "sha256": f.sha256,
                "data_as_of": now_iso()[:10],
                "notes": [f"{len(models)} models in {page} request(s)"]})
    return out
