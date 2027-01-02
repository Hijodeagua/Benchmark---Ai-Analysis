"""Turn source payloads into one snapshot dict (the shape of latest.json)."""
from __future__ import annotations

import math
import re
from datetime import date, timedelta

from pipeline import spotlight, tiers
from pipeline.config import DOMAINS, FEED_INFO, LOWER_IS_BETTER, SCHEMA_VERSION, SOURCES, STALE_FEED_DAYS, WEAK_FEED_TIER1_SHARE, LAB_ALIASES
from pipeline.registry import Registry, Resolution, provisional_id, write_auto_report, write_unmatched_report

SEED_ORDER = ("epoch", "aa")


def _names(payload: dict) -> list[str]:
    names = []
    for rows in (payload.get("feeds") or {}).values():
        names += [r["name"] for r in rows]
    names += [p["name"] for p in payload.get("prices") or []]
    return names


def resolve_all(reg: Registry, payloads: dict):
    """Seed the registry, resolve every source name. Returns (id_of, results, counts)."""
    for sid in SEED_ORDER:
        if payloads.get(sid):
            reg.seed(sid, payloads[sid].get("meta") or [])
    id_of, results, counts = {}, {}, {}
    provisional = {}
    for sid, p in payloads.items():
        if not p:
            continue
        meta = {m["name"]: m for m in p.get("meta") or []}
        names = _names(p)
        res: Resolution = reg.resolve(sid, names, meta)
        results[sid] = res
        counts[sid] = len(set(names))
        for (src, name), mid in res.matched.items():
            id_of[(src, name)] = mid
        for (src, name) in res.unmatched:
            pid = provisional_id(src, name)
            id_of[(src, name)] = pid
            m = meta.get(name, {})
            provisional[pid] = {"name": name, "lab": m.get("lab") or "", "release_date": m.get("release_date"),
                                "open_weights": m.get("open_weights"), "family": "", "provisional": True}
    return id_of, results, counts, provisional


def build_snapshot(payloads: dict, statuses: dict, data_date: str, generated_at: str,
                   reg: Registry | None = None, write_reports: bool = True) -> dict:
    reg = reg or Registry()
    id_of, results, counts, provisional = resolve_all(reg, payloads)

    # ---- feeds ----
    feeds_out = {}
    for sid, p in payloads.items():
        if not p:
            continue
        for fid, rows in (p.get("feeds") or {}).items():
            best = {}
            for r in rows:
                mid = id_of[(sid, r["name"])]
                hib = fid not in LOWER_IS_BETTER
                better = (lambda a, b: a > b) if hib else (lambda a, b: a < b)
                if mid not in best or better(r["score"], best[mid]["score"]):
                    best[mid] = {"id": mid, "score": r["score"], "se": r.get("se"), "source_name": r["name"]}
            entries = list(best.values())
            info = FEED_INFO.get(fid, {"label": fid, "metric": "score", "unit": ""})
            tmap, method = tiers.assign(entries, higher_is_better=fid not in LOWER_IS_BETTER,
                                        log_scale=bool(info.get("log")))
            entries.sort(key=lambda e: (tmap[e["id"]], -e["score"] if fid not in LOWER_IS_BETTER else e["score"]))
            feeds_out[fid] = {
                "source": sid, "label": info["label"], "metric": info["metric"], "unit": info["unit"],
                "higher_is_better": fid not in LOWER_IS_BETTER, "method": method,
                "entries": [{"model_id": e["id"], "score": round(e["score"], 6),
                             "se": None if e["se"] is None else round(e["se"], 6),
                             "tier": tmap[e["id"]], "source_name": e["source_name"]} for e in entries],
            }

    # ---- models (only those that appear somewhere) ----
    used = {e["model_id"] for f in feeds_out.values() for e in f["entries"]}
    prices = {}
    for sid in ("aa", "openrouter"):
        p = payloads.get(sid)
        for row in (p or {}).get("prices") or []:
            mid = id_of.get((sid, row["name"]))
            if mid is None:
                continue
            used.add(mid)
            prices.setdefault(mid, {})[sid] = {k: (None if row.get(k) is None else round(float(row[k]), 6))
                                               for k in ("input", "output", "blended", "tps")}
    models = {}
    for mid in sorted(used):
        if mid in reg.models:
            r = reg.models[mid]
            models[mid] = {"name": r["name"], "lab": r.get("lab") or "", "release_date": r.get("release_date") or None,
                           "open_weights": r.get("open_weights"), "family": r.get("family") or "", "provisional": False}
        else:
            models[mid] = provisional[mid]
    # Provisional records carry the source's lab spelling ("anthropic"); use the
    # registry's spelling when it differs only in case or punctuation.
    canon_lab = {}
    for r in reg.models.values():
        if r.get("lab"):
            canon_lab.setdefault(re.sub(r"[^a-z0-9]", "", r["lab"].lower()), r["lab"])
    for m in models.values():
        if m["provisional"] and m["lab"]:
            m["lab"] = canon_lab.get(re.sub(r"[^a-z0-9]", "", m["lab"].lower()), m["lab"])
        if m["lab"]:
            m["lab"] = LAB_ALIASES.get(re.sub(r"[^a-z0-9]", "", m["lab"].lower()), m["lab"])

    # ---- domains ----
    def _rel(mid):
        return (models.get(mid) or {}).get("release_date") or ""

    def _z(fid):
        f = feeds_out[fid]
        sc = [e["score"] for e in f["entries"]]
        if len(sc) < 2:
            return {}
        if FEED_INFO.get(fid, {}).get("log"):
            sc = [math.log(max(x, 1e-9)) for x in sc]
        mu = sum(sc) / len(sc)
        sd = (sum((x - mu) ** 2 for x in sc) / len(sc)) ** 0.5 or 1.0
        sign = 1 if f["higher_is_better"] else -1
        return {e["model_id"]: sign * (x - mu) / sd for e, x in zip(f["entries"], sc)}

    domains_out = []
    for d in DOMAINS:
        present = [f for f in d["feeds"] if f in feeds_out]
        newest = {f: max((_rel(e["model_id"]) for e in feeds_out[f]["entries"]), default="") for f in present}
        top = max(newest.values(), default="")
        stale = set()
        if top:
            cutoff = (date.fromisoformat(top) - timedelta(days=STALE_FEED_DAYS)).isoformat()
            stale = {f for f in present if newest[f] and newest[f] < cutoff}
        # A feed that puts most of its models in tier 1 cannot separate them; show it, don't count it.
        weak = {f for f in present if feeds_out[f]["entries"] and
                sum(e["tier"] == 1 for e in feeds_out[f]["entries"]) / len(feeds_out[f]["entries"]) > WEAK_FEED_TIER1_SHARE}
        voting = set(present) - stale - weak
        head = d.get("headline") or (present[0] if len(present) == 1 else None)
        if head in present:
            voting = {head}  # one headline source decides the tier; others are context only
        zs = {f: _z(f) for f in present}
        per_model = {}
        for fid in present:
            for e in feeds_out[fid]["entries"]:
                per_model.setdefault(e["model_id"], {})[fid] = {"tier": e["tier"], "method": feeds_out[fid]["method"]}
        entries = []
        for mid, by_feed in per_model.items():
            if head in present and head not in by_feed:
                continue  # not scored by the headline source
            if not set(by_feed) - weak:
                continue  # only scored by feeds where most models tie: no meaningful domain tier
            t, support = tiers.combine(by_feed, voting)
            zv = [zs[f][mid] for f in by_feed if f in voting and mid in zs[f]] or \
                 [zs[f][mid] for f in by_feed if mid in zs[f]]
            entries.append({"model_id": mid, "tier": t, "support": support,
                            "feeds": {f: v["tier"] for f, v in by_feed.items()},
                            "_z": sum(zv) / len(zv) if zv else 0.0,
                            "_cov": sum(1 for f in by_feed if f in voting)})
        # Within a tier: models covered by more voting feeds first, then lower mean
        # feed tier, then higher average standardized score.
        if head in present:
            hs = {e["model_id"]: e["score"] for e in feeds_out[head]["entries"]}
            sign = -1 if feeds_out[head]["higher_is_better"] else 1
            entries.sort(key=lambda e: (e["tier"], sign * hs[e["model_id"]], e["model_id"]))
        else:
            entries.sort(key=lambda e: (e["tier"], -e["_cov"], e["support"]["mean_tier"], -e["_z"], e["model_id"]))
        for e in entries:
            e.pop("_z"); e.pop("_cov")
        # Grade: distance from the top score of the headline source, 100 = top.
        #   Arena ratings (Elo scale): 2 x expected win rate against the top model, so
        #   100 pts behind = 72, 200 = 48, 400 = 18.
        #   Other scores: position between the lowest (0) and highest (100) score.
        gfeed = head if head in present else None
        if gfeed:
            f = feeds_out[gfeed]
            sc = {e["model_id"]: e["score"] for e in f["entries"]}
            hib = f["higher_is_better"]
            best = max(sc.values()) if hib else min(sc.values())
            worst = min(sc.values()) if hib else max(sc.values())
            elo = FEED_INFO.get(gfeed, {}).get("metric") == "Arena rating"
            for e in entries:
                x = sc[e["model_id"]]
                if elo:
                    g = 200 / (1 + 10 ** ((best - x) / 400))
                else:
                    g = 100 if best == worst else 100 * (x - worst) / (best - worst)
                e["grade"] = max(0, min(100, round(g)))
        else:
            n = len(entries)
            for i, e in enumerate(entries):
                e["grade"] = 100 if n == 1 else round(100 * (n - 1 - i) / (n - 1))
        leaders = {}
        for fid in present:
            if feeds_out[fid]["entries"]:
                ents = feeds_out[fid]["entries"]
                key = (lambda e: e["score"]) if feeds_out[fid]["higher_is_better"] else (lambda e: -e["score"])
                leaders[fid] = max(ents, key=key)["model_id"]
        domains_out.append({"id": d["id"], "name": d["name"], "status": d["status"],
                            "feeds": d["feeds"], "feeds_with_data": present,
                            "stale_feeds": sorted(stale), "weak_feeds": sorted(weak - stale),
                            "headline": head if head in present else None,
                            "entries": entries, "top_point_estimate": leaders})

    # ---- history ----
    history = {}
    for sid, p in payloads.items():
        for fid, h in ((p or {}).get("history") or {}).items():
            history[fid] = h

    # cross-source matching stat: canonical models present in 2+ sources
    sources_per_model = {}
    for (sid, _), mid in id_of.items():
        if mid in used and not mid.count("~"):
            sources_per_model.setdefault(mid, set()).add(sid)
    multi = sum(1 for s in sources_per_model.values() if len(s) >= 2)

    if write_reports:
        best_tier = {}
        for fid, f in feeds_out.items():
            for e in f["entries"]:
                k = (f["source"], e["source_name"])
                best_tier[k] = min(best_tier.get(k, 9), e["tier"])
        write_unmatched_report(results, counts, best_tier=best_tier)
        write_auto_report(results)
        reg.save()

    spot = spotlight.build(reg.models, domains_out, feeds_out)
    for c in spot["recent"]:
        for m in [c] + ([c["predecessor"]] if c["predecessor"] else []):
            if m["model_id"] not in models and m["model_id"] in reg.models:
                r = reg.models[m["model_id"]]
                models[m["model_id"]] = {"name": r["name"], "lab": r.get("lab") or "", "release_date": r.get("release_date") or None,
                                         "open_weights": r.get("open_weights"), "family": r.get("family") or "", "provisional": False}

    return {
        "schema_version": SCHEMA_VERSION,
        "data_date": data_date,
        "generated_at": generated_at,
        "sources": {sid: dict(statuses[sid], name=SOURCES[sid]["name"], url=SOURCES[sid]["url"],
                              license=SOURCES[sid]["license"], attribution=SOURCES[sid]["attribution"])
                    for sid in SOURCES},
        "models": models,
        "feeds": feeds_out,
        "domains": domains_out,
        "prices": prices,
        "history": history,
        "spotlight": spot,
        "registry": {"models_shown": len(models),
                     "matched_in_2plus_sources": multi,
                     "unmatched": {sid: len(r.unmatched) for sid, r in results.items()}},
    }
