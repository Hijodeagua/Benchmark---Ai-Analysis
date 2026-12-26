"""Compare two snapshots and produce the small, stable changes.json."""
from __future__ import annotations

from pipeline.config import PRICE_CHANGE_THRESHOLD, SCHEMA_VERSION


def _domain_tiers(snap: dict) -> dict:
    return {d["id"]: {e["model_id"]: e["tier"] for e in d["entries"]} for d in snap.get("domains", [])}


def _name(snap: dict, mid: str) -> str:
    return (snap.get("models", {}).get(mid) or {}).get("name", mid)


def _ref(snap, mid):
    return None if mid is None else {"model_id": mid, "name": _name(snap, mid)}


def compute(today: dict, previous: dict | None, generated_at: str) -> dict:
    out = {
        "schema_version": SCHEMA_VERSION,
        "date": today["data_date"],
        "previous_date": previous["data_date"] if previous else None,
        "generated_at": generated_at,
        "new_models": [],
        "tier_changes": [],
        "price_changes": [],
        "new_leaders": [],
        "sources_failed": [],
    }
    for sid, s in sorted(today["sources"].items()):
        if s["status"] != "ok":
            out["sources_failed"].append({"source": sid, "status": s["status"],
                                          "message": s.get("message", ""), "last_success": s.get("last_success")})
    if previous:
        t_now, t_prev = _domain_tiers(today), _domain_tiers(previous)
        prev_models = {m for d in t_prev.values() for m in d}
        now_models = {}
        for did, ents in t_now.items():
            for mid in ents:
                now_models.setdefault(mid, []).append(did)
        for mid in sorted(set(now_models) - prev_models):
            m = today["models"].get(mid, {})
            out["new_models"].append({"model_id": mid, "name": m.get("name", mid), "lab": m.get("lab", ""),
                                      "domains": sorted(now_models[mid])})
        for did in sorted(t_now):
            for mid in sorted(t_now[did]):
                old = t_prev.get(did, {}).get(mid)
                new = t_now[did][mid]
                if old is not None and old != new:
                    out["tier_changes"].append({"domain": did, "model_id": mid, "name": _name(today, mid),
                                                "from": old, "to": new})
        for mid in sorted(today.get("prices", {})):
            for src, p in sorted(today["prices"][mid].items()):
                q = previous.get("prices", {}).get(mid, {}).get(src)
                if not q:
                    continue
                for field in ("input", "output", "blended"):
                    a, b = q.get(field), p.get(field)
                    if a and b is not None and a > 0:
                        pct = (b - a) / a
                        if abs(pct) > PRICE_CHANGE_THRESHOLD:
                            out["price_changes"].append({"model_id": mid, "name": _name(today, mid), "source": src,
                                                         "field": field, "from": a, "to": b, "pct": round(pct * 100, 1)})
        prev_lead = {d["id"]: d.get("top_point_estimate", {}) for d in previous.get("domains", [])}
        for d in today["domains"]:
            for fid, mid in sorted(d.get("top_point_estimate", {}).items()):
                old = prev_lead.get(d["id"], {}).get(fid)
                if old is not None and old != mid:
                    out["new_leaders"].append({"domain": d["id"], "feed": fid,
                                               "previous": _ref(previous, old), "current": _ref(today, mid)})
    out["counts"] = {k: len(out[k]) for k in ("new_models", "tier_changes", "price_changes", "new_leaders", "sources_failed")}
    return out
