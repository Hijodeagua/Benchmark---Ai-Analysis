import pandas as pd
import pytest

from study import config as C
from study import launches as L
from study import outcomes as O
from study import run as R
from study import sources as S
from study.names import Registry, base_name, model_class, slug

MODELS = [
    {"model_id": "alpha-2", "name": "Alpha 2", "lab": "LabA", "release_date": "2025-03-01", "open_weights": "false", "family": "Alpha"},
    {"model_id": "alpha-2-mini", "name": "Alpha 2 mini", "lab": "LabA", "release_date": "2025-03-01", "open_weights": "false", "family": "Alpha"},
    {"model_id": "beta-9", "name": "Beta 9", "lab": "LabB", "release_date": "2025-02-01", "open_weights": "true", "family": "Beta"},
    {"model_id": "old-1", "name": "Old 1", "lab": "LabB", "release_date": "2024-06-01", "open_weights": "false", "family": "Old"},
]
MAPPING = [{"source": "arena", "source_name": "Alpha 2 (High)", "model_id": "alpha-2", "status": "auto_exact", "note": ""},
           {"source": "epoch", "source_name": "alpha-2_high", "model_id": "alpha-2", "status": "seed", "note": ""}]


def board(date, rows, config="text_style_control", category="overall"):
    return [{"config": config, "category": category, "date": date, "model_name": n, "organization": org,
             "license": lic, "rating": r, "rating_lower": r - w, "rating_upper": r + w}
            for n, org, lic, r, w in rows]


@pytest.fixture
def arena():
    rows = []
    # Before Alpha 2: Beta 9 leads.
    rows += board("2025-02-10", [("Beta 9", "LabB", "MIT", 1400, 5), ("Old 1", "LabB", "Proprietary", 1350, 5)])
    # Day 90 for Alpha 2 is 2025-05-30. The 05-20 board is the one to use; 06-05 is too late.
    rows += board("2025-05-20", [("Alpha 2 (High)", "LabA", "Proprietary", 1450, 6), ("Alpha 2", "LabA", "Proprietary", 1430, 6),
                                 ("Beta 9", "LabB", "MIT", 1445, 6), ("Alpha 2 mini", "LabA", "Proprietary", 1380, 5),
                                 ("Old 1", "LabB", "Proprietary", 1350, 5), ("Gamma-20250401", "LabC", "Apache 2.0", 1300, 5)])
    rows += board("2025-06-05", [("Alpha 2 (High)", "LabA", "Proprietary", 1300, 5), ("Beta 9", "LabB", "MIT", 1500, 5),
                                 ("Gamma-20250401", "LabC", "Apache 2.0", 1300, 5)])
    rows += board("2025-05-20", [("Alpha 2", "LabA", "Proprietary", 1200, 5), ("Beta 9", "LabB", "MIT", 1300, 5)],
                  config="webdev")
    return L.tag_arena(pd.DataFrame(rows), Registry(MODELS, MAPPING))


@pytest.fixture
def reg():
    return Registry(MODELS, MAPPING)


def test_names():
    assert base_name("Claude Sonnet 4.5 (High, 32K, 20250929)") == "Claude Sonnet 4.5"
    assert base_name("DeepSeek-V4.1-Flash-20260910 (Max)") == "DeepSeek-V4.1-Flash"
    assert base_name("Gemini 3.1 Pro Preview") == "Gemini 3.1 Pro"
    assert slug("GPT-5.6 Sol") == "gpt-5-6-sol"
    assert base_name("claude-3-7-sonnet-20250219-thinking-32k") == "claude-3-7-sonnet"
    assert base_name("gemma-3-27b-it") == "gemma-3-27b" and base_name("o3-mini-high") == "o3-mini"
    assert base_name("grok-3-preview-02-24") == "grok-3" and base_name("gemini-2.0-flash-001") == "gemini-2.0-flash"
    assert model_class("GPT-5.6 Luna") == "small" and model_class("Gemini 3.5 Flash-Lite") == "small"
    assert model_class("Claude Sonnet 5") == "mid" and model_class("Claude Opus 5.5") == "flagship"


def test_registry_matching(reg):
    assert reg.launch_id("arena", "Alpha 2 (High)") == ("alpha-2", True)
    assert reg.launch_id("arena", "Alpha 2 mini") == ("alpha-2-mini", True)
    assert reg.launch_id("arena", "Gamma-20250401") == ("gamma", False)


def test_launch_registry(arena, reg):
    la = L.build(arena, reg, "2026-12-12").set_index("launch_id")
    assert "old-1" not in la.index  # released before the window
    assert la.loc["alpha-2", "release_date"] == "2025-03-01" and la.loc["alpha-2", "day90"] == "2025-05-30"
    assert la.loc["alpha-2", "arm"] == "backfill" and la.loc["alpha-2", "variants"] == 2
    assert la.loc["gamma", "release_date_source"] == "arena_first_seen"
    assert la.loc["alpha-2-mini", "class"] == "small"
    assert bool(la.loc["alpha-2", "outcome_due"])


def test_point_in_time_and_tiers(arena, reg):
    la = L.build(arena, reg, "2026-12-12")
    out = O.compute(la, arena, {}, reg)
    row = out[(out.launch_id == "alpha-2") & (out.feed == "arena:text:overall") & (out.scope == "overall") & (out.domain == "general")].iloc[0]
    assert row.snapshot_date == "2025-05-20" and row.gap_days == 10  # never the later 06-05 board
    assert row["rank"] == 1 and row.tier == 1
    # Beta 9 overlaps the leader's interval, so it is tied for first; the mini is not.
    b = out[(out.launch_id == "beta-9") & (out.feed == "arena:text:overall") & (out.scope == "overall") & (out.domain == "general")].iloc[0]
    assert b.snapshot_date == "2025-02-10"  # its own day 90 is 2025-05-02
    m = out[(out.launch_id == "alpha-2-mini") & (out.feed == "arena:text:overall") & (out.scope == "overall") & (out.domain == "general")].iloc[0]
    assert m.tier == 2 and m.rank_ub > 1
    # Class scope: the mini is the only small model, so it leads its class.
    mc = out[(out.launch_id == "alpha-2-mini") & (out.feed == "arena:text:overall") & (out.scope == "class")].iloc[0]
    assert mc.tier == 1 and mc.n_models == 1
    # Open-weights domain ranks among open models only.
    g = out[(out.launch_id == "gamma") & (out.domain == "open_weights")].iloc[0]
    assert g.n_models == 2 and g["rank"] == 2
    # No vision board exists: no snapshot, no tier.
    v = out[(out.launch_id == "alpha-2") & (out.domain == "vision") & (out.scope == "overall")].iloc[0]
    assert pd.isna(v.snapshot_date) and pd.isna(v.tier)


def test_arena_tied_for_first():
    rows = pd.DataFrame({"launch_id": ["a", "b", "c"], "rating": [1500, 1495, 1400],
                         "rating_lower": [1490, 1485, 1390], "rating_upper": [1510, 1505, 1410]})
    t = O.arena_board(rows).set_index("launch_id")["tier"].to_dict()
    assert t == {"a": 1, "b": 1, "c": 2}


def test_epoch_reconstruction(arena, reg):
    la = L.build(arena, reg, "2026-12-12")
    ep = {"epoch:swe_bench_verified": pd.DataFrame({
        "model_name": ["alpha-2_high", "Beta 9", "future-model"], "score": [0.70, 0.50, 0.95],
        "se": [0.02, 0.02, 0.01], "release_date": ["2025-03-01", "2025-02-01", "2025-09-01"],
        "run_date": ["2025-03-05", "2025-02-03", "2025-09-02"]})}
    out = O.compute(la, arena, ep, reg)
    row = out[(out.launch_id == "alpha-2") & (out.feed == "epoch:swe_bench_verified") & (out.scope == "overall")].iloc[0]
    assert row.method == "epoch_run_dates" and row.n_models == 2 and row.tier == 1  # future-model is excluded
    # Beta 9's day 90 is 2025-05-02; a run started after that would not count for it.
    late = {"epoch:swe_bench_verified": ep["epoch:swe_bench_verified"].assign(run_date=["2025-03-05", "2025-08-01", "2025-09-02"])}
    lb = O.compute(la, arena, late, reg)
    b = lb[(lb.launch_id == "beta-9") & (lb.feed == "epoch:swe_bench_verified") & (lb.scope == "overall")].iloc[0]
    assert not b.rated and b.tier == 3
    tiers = O.domain_tiers(out)
    c = tiers[(tiers.launch_id == "alpha-2") & (tiers.domain == "coding") & (tiers.scope == "overall")].iloc[0]
    # Text coding has no board here; webdev puts Alpha 2 second of two (tier 2); SWE-bench says tier 1.
    assert c.primary_tier == 2 and c.secondary_tier == 1 and not c.contested


def test_adoption(arena, reg):
    la = L.build(arena, reg, "2026-12-12")
    days = pd.date_range("2025-05-01", "2025-06-10").strftime("%Y-%m-%d")
    daily = pd.DataFrame([{"date": d, "model_permaslug": s, "total_tokens": t} for d in days
                          for s, t in [("laba/alpha-2-20250301", 900.0), ("labb/beta-9", 100.0), ("other", 5000.0)]])
    ad = O.adoption(la, daily).set_index("launch_id")
    assert ad.loc["alpha-2", "rank"] == 1 and bool(ad.loc["alpha-2", "top10"])
    assert ad.loc["alpha-2", "window_start"] == "2025-05-24"
    assert not bool(ad.loc["alpha-2-mini", "top10"]) and not ad.loc["alpha-2-mini", "matched_slug"]


def test_epoch_normalize_tolerates_missing_files():
    notes = []
    tables = {"swe_bench_verified.csv": pd.DataFrame({"Model version": ["m"], "Best score (across scorers)": [0.5],
                                                      "stderr": [0.1], "Release date": ["2025-01-02"],
                                                      "Started at": ["2025-01-05T10:00:00Z"]}),
              "swe_bench_verified_external.csv": pd.DataFrame({"x": [1]})}
    tables["eci_scores.csv"] = pd.DataFrame({"Model": ["m"], "eci": [150.0], "eci_ci_low": [146.08], "eci_ci_high": [153.92],
                                             "date": ["2025-01-02"]})
    out = S.normalize_epoch(tables, notes)
    assert abs(out["epoch:eci"].iloc[0]["se"] - 2.0) < 1e-6 and out["epoch:eci"].iloc[0]["release_date"] == "2025-01-02"
    assert sorted(out) == ["epoch:eci", "epoch:swe_bench_verified"] and out["epoch:swe_bench_verified"].iloc[0]["score"] == 0.5
    assert any("frontiermath" in n for n in notes)


def test_end_to_end_offline(arena, reg, monkeypatch, tmp_path):
    raw = arena[["config", "category", "date", "model_name", "organization", "license", "rating", "rating_lower", "rating_upper"]]
    monkeypatch.setattr(S, "fetch_arena", lambda notes: raw)
    monkeypatch.setattr(S, "fetch_epoch", lambda notes: {})
    monkeypatch.setattr(S, "fetch_openrouter", lambda notes, today: None)
    monkeypatch.setattr(R, "Registry", lambda: reg)
    monkeypatch.setattr(C, "DATA", tmp_path / "data")
    monkeypatch.setattr(C, "REPORTS", tmp_path / "reports")
    assert R.main(["--today", "2026-12-12"]) == 0
    report = (tmp_path / "reports" / "phase2_coverage.md").read_text()
    assert "NO-GO" in report and "Skipped: no `OPENROUTER_API_KEY`" in report  # vision has no board in the fixture
    assert len(pd.read_csv(tmp_path / "data" / "launches.csv")) == 4


def test_partial_domain_gap_does_not_fail_go(arena, reg):
    la = L.build(arena, reg, "2026-12-12")
    due = la[la["outcome_due"] & (la["arm"] == "backfill")]
    full = [{"launch_id": i, "domain": d, "scope": spec.get("filter") or "overall", "primary_tier": 2, "secondary_tier": None,
             "primary_rated": True, "secondary_rated": False, "stale_snapshot": False, "contested": False}
            for i in due["launch_id"] for d, spec in C.DOMAINS.items()]
    tiers = pd.DataFrame(full)
    no_agentic = tiers[tiers["domain"] != "agentic"]
    assert R.coverage_report(la, None, no_agentic, None, None, [], "2026-12-12")[1] is True
    no_vision = tiers[tiers["domain"] != "vision"]
    assert R.coverage_report(la, None, no_vision, None, None, [], "2026-12-12")[1] is False


def test_overrides(arena, reg):
    ov = pd.DataFrame([
        {"launch_id": "alpha-2-mini", "action": "merge", "merge_into": "alpha-2", "release_date": "", "class": "", "display_name": "", "open_weights": "", "note": ""},
        {"launch_id": "gamma", "action": "drop", "merge_into": "", "release_date": "", "class": "", "display_name": "", "open_weights": "", "note": ""},
        {"launch_id": "beta-9", "action": "keep", "merge_into": "", "release_date": "2025-01-20", "class": "mid", "display_name": "Beta Nine", "open_weights": "false", "note": ""},
    ])
    a = L.apply_merges(arena, ov)
    assert "alpha-2-mini" not in set(a["launch_id"])
    la = L.apply_overrides(L.build(a, reg, "2026-12-12"), ov, "2026-12-12").set_index("launch_id")
    assert "gamma" not in la.index and "alpha-2-mini" not in la.index
    b = la.loc["beta-9"]
    assert b["release_date"] == "2025-01-20" and b["day90"] == "2025-04-20" and b["release_date_source"] == "manual_review"
    assert b["class"] == "mid" and b["name"] == "Beta Nine" and not b["open_weights"] and b["class_reviewed"]
    assert not la.loc["alpha-2", "class_reviewed"]  # no override row: still unreviewed
    # Alpha 2 now owns the mini's Arena entries as variants.
    assert la.loc["alpha-2", "variants"] == 3


def test_arena_ranks_by_launch_not_entry():
    # Lab X has four effort variants of one model above model Y; Y is still second.
    rows = pd.DataFrame({"launch_id": ["x", "x", "x", "x", "y"], "rating": [1500, 1499, 1498, 1497, 1400],
                         "rating_lower": [1495, 1494, 1493, 1492, 1395], "rating_upper": [1505, 1504, 1503, 1502, 1405]})
    b = O.arena_board(rows).set_index("launch_id")
    assert b.loc["y", "rank"] == 2 and b.loc["y", "rank_ub"] == 2 and b.loc["x", "rank"] == 1


def test_collect_helpers():
    from study.collect import matches, to_text
    assert to_text("<p>GPT-5 is <b>great</b></p><blockquote>quoted</blockquote>").startswith("GPT-5 is great")
    L = {"keywords": ["deepseek-r1", "r1"], "require_any": ["deepseek"]}
    assert matches("The R1 model from DeepSeek", L) == ["r1:1"]
    assert matches("Formula R1 racing", L) == []
    assert matches("r10 and br1", {"keywords": ["r1"]}) == []
