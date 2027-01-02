"""Tier assignment on hand-built fixtures where the right answer is known."""
from pipeline import tiers


def E(i, s, se):
    return {"id": i, "score": s, "se": se}


def test_known_tiers_with_uncertainty():
    # A-B gap 2 / sqrt(8)=0.71 -> tie. C: 8/2.83=2.83 -> separate, new reference.
    # D: 2/sqrt(5)=0.89 -> ties C. E: 12/2.24 -> separate. F: 0.5/1.12 -> ties E. G, H -> tier 4.
    ents = [E("A", 100, 2), E("B", 98, 2), E("C", 92, 2), E("D", 90, 1),
            E("E", 80, 1), E("F", 79.5, 0.5), E("G", 60, 1), E("H", 50, 1)]
    assert tiers.tiers_with_uncertainty(ents) == {"A": 1, "B": 1, "C": 2, "D": 2, "E": 3, "F": 3, "G": 4, "H": 4}


def test_tier_is_relative_to_leader_not_chained():
    # B ties A, C ties B but not A: C must be tier 2.
    ents = [E("A", 100, 1), E("B", 98, 1), E("C", 96, 1)]
    assert tiers.tiers_with_uncertainty(ents) == {"A": 1, "B": 1, "C": 2}


def test_boundary_uses_90_percent_two_sided():
    se = 1 / 2 ** 0.5  # combined se = 1
    assert tiers.tiers_with_uncertainty([E("A", 1.64, se), E("B", 0, se)]) == {"A": 1, "B": 1}
    assert tiers.tiers_with_uncertainty([E("A", 1.65, se), E("B", 0, se)]) == {"A": 1, "B": 2}


def test_lower_is_better():
    ents = [E("cheap", 1, 0.1), E("mid", 5, 0.1), E("dear", 9, 0.1)]
    assert tiers.tiers_with_uncertainty(ents, higher_is_better=False) == {"cheap": 1, "mid": 2, "dear": 3}


def test_bands_without_uncertainty():
    ents = [E("a", 100, None), E("b", 95, None), E("c", 80, None), E("d", 60, None), E("e", 0, None)]
    t, method = tiers.assign(ents)
    assert method == "bands"
    assert t == {"a": 1, "b": 1, "c": 2, "d": 3, "e": 4}


def test_bands_lower_is_better_log():
    ents = [E("x", 0.1, None), E("y", 1, None), E("z", 10, None)]
    t, _ = tiers.assign(ents, higher_is_better=False, log_scale=True)
    assert t == {"x": 1, "y": 3, "z": 4}


def test_mixed_se_falls_back_to_bands():
    _, method = tiers.assign([E("a", 1, 0.1), E("b", 0.5, None)])
    assert method == "bands"


def test_combine_support():
    t, sup = tiers.combine({"f1": {"tier": 1, "method": "uncertainty"},
                            "f2": {"tier": 2, "method": "uncertainty"},
                            "f3": {"tier": 2, "method": "bands"}})
    assert t == 1  # mean 1.5 among uncertainty feeds -> exact half goes to the better tier
    assert sup == {"agree": 1, "total": 3, "uncertainty_feeds": 2, "mean_tier": 1.5}


def test_combine_split_sources_do_not_lift_to_tier_1():
    t, _ = tiers.combine({"f1": {"tier": 4, "method": "uncertainty"},
                          "f2": {"tier": 1, "method": "uncertainty"}})
    assert t == 2  # mean 2.5 -> 2, not tier 1 from a single favourable source


def test_combine_stale_feed_does_not_vote():
    by = {"fresh1": {"tier": 4, "method": "uncertainty"},
          "fresh2": {"tier": 1, "method": "uncertainty"},
          "stale": {"tier": 1, "method": "uncertainty"}}
    assert tiers.combine(by)[0] == 2
    assert tiers.combine(by, voting={"fresh1", "fresh2"})[0] == 2
    assert tiers.combine({"stale": {"tier": 1, "method": "uncertainty"}}, voting={"fresh1"})[0] == 1
