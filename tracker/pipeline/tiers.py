"""Tier assignment.

With uncertainty (each entry has a standard error):
  Sort by score. Tier 1 is the leader plus every model whose gap to the
  leader is not significant at the two-sided 90% level:
      (s_leader - s_i) / sqrt(se_leader^2 + se_i^2) <= 1.645
  Remove tier 1, take the best remaining model as the new reference, repeat.
  Tier 4 collects everything left after three tiers.

Without uncertainty (no standard errors in the source):
  Rescale scores to 0..1 across the feed (flipped when lower is better) and
  cut at 0.90 / 0.75 / 0.50. These tiers carry method "bands" and the page
  labels them "no uncertainty available".
"""
from __future__ import annotations

import math

from pipeline.config import BAND_CUTS, MAX_TIERS, TIER_Z


def _separable(a: dict, b: dict, z: float) -> bool:
    se = math.sqrt((a["se"] or 0) ** 2 + (b["se"] or 0) ** 2)
    gap = a["score"] - b["score"]
    if se == 0:
        return gap > 0
    return gap / se > z


def tiers_with_uncertainty(entries: list[dict], z: float = TIER_Z, higher_is_better: bool = True,
                           max_tiers: int = MAX_TIERS) -> dict[str, int]:
    sign = 1 if higher_is_better else -1
    remaining = sorted(entries, key=lambda e: -sign * e["score"])
    remaining = [dict(e, score=sign * e["score"]) for e in remaining]
    out, tier = {}, 1
    while remaining:
        if tier == max_tiers:
            for e in remaining:
                out[e["id"]] = tier
            break
        ref = remaining[0]
        members = [e for e in remaining if not _separable(ref, e, z)]
        for e in members:
            out[e["id"]] = tier
        ids = {e["id"] for e in members}
        remaining = [e for e in remaining if e["id"] not in ids]
        tier += 1
    return out


def tiers_by_bands(entries: list[dict], higher_is_better: bool = True, log_scale: bool = False,
                   cuts=BAND_CUTS) -> dict[str, int]:
    if not entries:
        return {}
    vals = {e["id"]: (math.log10(e["score"]) if log_scale and e["score"] > 0 else e["score"]) for e in entries}
    lo, hi = min(vals.values()), max(vals.values())
    span = hi - lo
    out = {}
    for k, v in vals.items():
        x = 1.0 if span == 0 else (v - lo) / span
        if not higher_is_better:
            x = 1 - x
        t = 1
        for c in cuts:
            if x >= c:
                break
            t += 1
        out[k] = t
    return out


def assign(entries: list[dict], higher_is_better: bool = True, log_scale: bool = False) -> tuple[dict, str]:
    """Return ({id: tier}, method). Uses uncertainty only if every entry has an se."""
    if entries and all(e.get("se") is not None and e["se"] >= 0 for e in entries):
        return tiers_with_uncertainty(entries, higher_is_better=higher_is_better), "uncertainty"
    return tiers_by_bands(entries, higher_is_better=higher_is_better, log_scale=log_scale), "bands"


def combine(by_feed: dict[str, dict], voting: set[str] | None = None) -> tuple[int, dict]:
    """Domain-level tier for one model from its per-feed tiers.

    Returns (tier, support). The domain tier is the mean of the per-feed tiers,
    rounded to the nearest tier (exact halves go to the better tier), over
    feeds that measure uncertainty; if none covers the model, over band-based
    feeds. Feeds not in `voting` (stale feeds) are shown but do not vote,
    unless they are the only feeds covering the model. `support` says how many
    covering feeds put the model in that tier out of how many cover it.
    """
    vote = {f: v for f, v in by_feed.items() if voting is None or f in voting} or by_feed
    unc = {f: v for f, v in vote.items() if v["method"] == "uncertainty"}
    pool = unc or vote
    mean = sum(v["tier"] for v in pool.values()) / len(pool)
    tier = int(mean + 0.5) if mean % 1 != 0.5 else int(mean)
    agree = sum(1 for v in by_feed.values() if v["tier"] == tier)
    return tier, {"agree": agree, "total": len(by_feed), "uncertainty_feeds": len(unc),
                  "mean_tier": round(mean, 3)}
