"""Writes the two-day dry-run fixtures. Run once; outputs are committed.

Day 2 differs from day 1 by exactly these planted changes:
  1. new model "Nova 2" (lab NovaLab) appears in the everyday feed
  2. "Beta One" moves from tier 2 to tier 1 in coding (its score rises)
  3. "Alpha One" blended price on aa drops 10.00 -> 8.00 (-20%); input 4 -> 3.2, output 28 -> 22.4
     "Gamma One" blended price moves 1.00 -> 1.03 (+3%, below the 5% threshold: must NOT appear)
  4. writing top point estimate moves from "Alpha One" to "Gamma One"
  5. openrouter fails on day 2
"delta-one" sits just below beta-one in webdev so that beta-one's move does
not shift anyone else's tier.
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).parent


def arena_feed(rows):
    return [{"name": n, "score": s, "se": se, "lab": lab, "open_weights": ow} for n, s, se, lab, ow in rows]


day1 = {
    "arena": {
        "source": "arena", "retrieved_at": "2026-01-01T06:00:00Z", "sha256": "a1", "data_as_of": "2025-12-30",
        "feeds": {
            "arena:webdev:overall": arena_feed([
                ("alpha-one", 1400, 4, "AlphaLab", False), ("beta-one", 1380, 4, "BetaLab", True),
                ("delta-one", 1379, 4, "DeltaLab", True), ("gamma-one", 1300, 4, "GammaLab", False)]),
            "arena:text_style_control:creative_writing": arena_feed([
                ("alpha-one", 1450, 5, "AlphaLab", False), ("gamma-one", 1440, 5, "GammaLab", False),
                ("beta-one", 1300, 5, "BetaLab", True)]),
            "arena:text_style_control:overall": arena_feed([
                ("alpha-one", 1420, 3, "AlphaLab", False), ("gamma-one", 1415, 3, "GammaLab", False),
                ("beta-one", 1350, 3, "BetaLab", True)]),
        },
        "history": {"arena:text_style_control:overall": {
            "by_lab": [{"date": "2025-12-01", "group": "AlphaLab", "best": 1400.0, "model": "alpha-one"},
                       {"date": "2025-12-30", "group": "AlphaLab", "best": 1420.0, "model": "alpha-one"}],
            "by_weights": [{"date": "2025-12-01", "group": "closed", "best": 1400.0, "model": "alpha-one"},
                           {"date": "2025-12-30", "group": "closed", "best": 1420.0, "model": "alpha-one"}]}},
        "meta": [], "notes": [],
    },
    "epoch": {
        "source": "epoch", "retrieved_at": "2026-01-01T06:00:00Z", "sha256": "e1", "data_as_of": "2025-12-01",
        "feeds": {"epoch:swe_bench_verified": [
            {"name": "alpha-one_high", "score": 0.80, "se": 0.02, "lab": "AlphaLab", "open_weights": False},
            {"name": "beta-one", "score": 0.70, "se": 0.02, "lab": "BetaLab", "open_weights": True}]},
        "meta": [
            {"name": "Alpha One", "lab": "AlphaLab", "release_date": "2025-06-01", "open_weights": False, "aliases": ["alpha-one", "alpha-one_high"]},
            {"name": "Beta One", "lab": "BetaLab", "release_date": "2025-08-01", "open_weights": True, "aliases": ["beta-one"]},
            {"name": "Gamma One", "lab": "GammaLab", "release_date": "2025-10-01", "open_weights": False, "aliases": ["gamma-one"]},
        ],
        "notes": [],
    },
    "aa": {
        "source": "aa", "retrieved_at": "2026-01-01T06:00:00Z", "sha256": "aa1", "data_as_of": "2026-01-01",
        "feeds": {"aa:price_blended": [
            {"name": "Alpha One", "score": 10.0, "se": None, "lab": "AlphaLab", "open_weights": False},
            {"name": "Gamma One", "score": 1.0, "se": None, "lab": "GammaLab", "open_weights": False}]},
        "prices": [{"name": "Alpha One", "input": 4.0, "output": 28.0, "blended": 10.0, "tps": 80.0},
                   {"name": "Gamma One", "input": 0.4, "output": 2.8, "blended": 1.0, "tps": 150.0}],
        "meta": [{"name": "Alpha One", "lab": "AlphaLab"}, {"name": "Gamma One", "lab": "GammaLab"}],
        "notes": [],
    },
    "openrouter": {
        "source": "openrouter", "retrieved_at": "2026-01-01T06:00:00Z", "sha256": "o1", "data_as_of": "2026-01-01",
        "feeds": {"openrouter:tau2_airline": [
            {"name": "alphalab/alpha-one", "score": 0.6, "se": 0.03, "lab": "alphalab", "open_weights": None}]},
        "prices": [], "meta": [], "notes": [],
    },
}

day2 = copy.deepcopy(day1)
for p in day2.values():
    p["retrieved_at"] = "2026-01-02T06:00:00Z"
# 1. new model
day2["arena"]["feeds"]["arena:text_style_control:overall"].append(
    {"name": "nova-2", "score": 1200, "se": 6, "lab": "NovaLab", "open_weights": True})
# 2. beta-one rises in webdev (tier 2 -> 1); epoch beta-one rises too so coding agrees
day2["arena"]["feeds"]["arena:webdev:overall"][1]["score"] = 1398
day2["epoch"]["feeds"]["epoch:swe_bench_verified"][1]["score"] = 0.79
# 3. prices
day2["aa"]["prices"][0].update(input=3.2, output=22.4, blended=8.0)
day2["aa"]["feeds"]["aa:price_blended"][0]["score"] = 8.0
day2["aa"]["prices"][1].update(blended=1.03)
day2["aa"]["feeds"]["aa:price_blended"][1]["score"] = 1.03
# 4. writing leader
day2["arena"]["feeds"]["arena:text_style_control:creative_writing"][1]["score"] = 1460

expected = {
    "new_models": ["arena~nova-2"],
    "tier_changes": [["coding", "beta-one", 2, 1]],
    "price_changes": [["alpha-one", "aa", "blended"], ["alpha-one", "aa", "input"], ["alpha-one", "aa", "output"]],
    "new_leaders": [["writing", "arena:text_style_control:creative_writing", "alpha-one", "gamma-one"]],
    "sources_failed": ["openrouter"],
}

if __name__ == "__main__":
    (HERE / "day1.json").write_text(json.dumps(day1, indent=1))
    (HERE / "day2.json").write_text(json.dumps(day2, indent=1))
    (HERE / "expected_changes.json").write_text(json.dumps(expected, indent=1))
    print("fixtures written")
