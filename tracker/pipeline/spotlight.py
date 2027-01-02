"""'Newest model' card: the most recent releases in the registry and how they
compare with their predecessor. Uses only data already in the snapshot plus the
hand-curated data/registry/links.json. No fetching, no LLM calls."""
from __future__ import annotations

import json
import re

from pipeline.config import REGISTRY

N_RECENT = 5


def line_key(name: str) -> str:
    """Product line without versions or sizes: 'GPT-6.3 Astra' -> 'gpt astra',
    'Qwen4-35B-A3B' -> 'qwen'."""
    out = []
    for t in re.split(r"[\s\-_]+", name.lower()):
        if not t or re.fullmatch(r"a?\d+(\.\d+)?[bkm]?|v\d+(\.\d+)?", t):
            continue
        t = re.sub(r"[\d.]+", "", t)
        if len(t) >= 2:
            out.append(t)
    return " ".join(out)


def _tiers(domains: list, feeds: dict, mid: str) -> list:
    out = []
    for d in domains:
        e = next((x for x in d["entries"] if x["model_id"] == mid), None)
        if e:
            scores = {f: next(({"score": y["score"], "se": y["se"], "tier": y["tier"]}
                               for y in feeds[f]["entries"] if y["model_id"] == mid), None) for f in e["feeds"]}
            out.append({"domain": d["id"], "tier": e["tier"], "grade": e.get("grade"), "support": e["support"], "scores": scores})
    return out


def build(reg_models: dict, domains: list, feeds: dict, links_path=REGISTRY / "links.json") -> dict:
    links = json.loads(links_path.read_text()) if links_path.exists() else {}
    dated = sorted((r for r in reg_models.values() if r.get("release_date")),
                   key=lambda r: (r["release_date"], r["model_id"]), reverse=True)
    scored = {e["model_id"] for d in domains for e in d["entries"]}

    def card(r):
        mid = r["model_id"]
        pred = None
        for p in dated:
            if (p["model_id"] != mid and p["release_date"] < r["release_date"] and p.get("lab") == r.get("lab")
                    and line_key(p["name"]) == line_key(r["name"]) and p["model_id"] in scored):
                pred = p
                break
        return {
            "model_id": mid, "name": r["name"], "lab": r.get("lab") or "", "release_date": r["release_date"],
            "open_weights": r.get("open_weights"), "tiers": _tiers(domains, feeds, mid),
            "predecessor": None if pred is None else {
                "model_id": pred["model_id"], "name": pred["name"], "release_date": pred["release_date"],
                "tiers": _tiers(domains, feeds, pred["model_id"])},
            "links": [l for l in links.get(mid, []) if isinstance(l, dict) and l.get("url", "").startswith("https://")],
        }

    return {"recent": [card(r) for r in dated[:N_RECENT]]}
