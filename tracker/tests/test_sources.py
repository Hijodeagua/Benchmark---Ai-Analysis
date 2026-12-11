"""Adapters raise SchemaChanged on missing columns, and skip AA without a key."""
import pandas as pd
import pytest

from pipeline.sources import SchemaChanged, SourceSkipped, aa, arena, epoch, openrouter


def test_arena_missing_column():
    with pytest.raises(SchemaChanged):
        arena.normalize_frame(pd.DataFrame({"model_name": ["x"]}), "text_style_control")


def test_arena_normalizes_and_uses_variance():
    df = pd.DataFrame({
        "model_name": ["a", "b", "a"], "organization": ["L", "M", "L"], "license": ["Proprietary", "MIT", "Proprietary"],
        "rating": [1400.0, 1390.0, 1380.0], "rating_lower": [1390.0, 1380.0, 1370.0], "rating_upper": [1410.0, 1400.0, 1390.0],
        "variance": [16.0, 25.0, 16.0], "vote_count": [100, 100, 50], "rank": [1, 2, 1],
        "category": ["overall", "overall", "overall"],
        "leaderboard_publish_date": ["2026-12-01", "2026-12-01", "2026-11-01"]})
    feeds, hist, cats = arena.normalize_frame(df, "text_style_control")
    rows = feeds["arena:text_style_control:overall"]
    assert {r["name"]: r["se"] for r in rows} == {"a": 4.0, "b": 5.0}
    assert {r["name"]: r["open_weights"] for r in rows} == {"a": False, "b": True}
    assert [h["date"] for h in hist["arena:text_style_control:overall"]["by_lab"]] == ["2026-11-01", "2026-12-01", "2026-12-01"]


def test_epoch_needs_metadata():
    with pytest.raises(SchemaChanged):
        epoch.normalize({"swe_bench_verified.csv": pd.DataFrame()})


def test_openrouter_missing_column():
    with pytest.raises(SchemaChanged):
        openrouter.normalize_leaderboard(pd.DataFrame({"benchmark": ["x"]}))


def test_aa_without_key(monkeypatch):
    monkeypatch.delenv("AA_API_KEY", raising=False)
    with pytest.raises(SourceSkipped):
        aa.fetch()


def test_aa_missing_field():
    with pytest.raises(SchemaChanged):
        aa.normalize([{"name": "x"}])
