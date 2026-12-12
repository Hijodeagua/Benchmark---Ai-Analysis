"""Registry mapping: exact matches, reviewed and rejected rows, no silent merges."""
import csv

from pipeline.registry import Registry, norm_key, write_unmatched_report


def make(tmp_path, mapping_rows=()):
    with (tmp_path / "mapping.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, ["source", "source_name", "model_id", "status", "note"])
        w.writeheader()
        for r in mapping_rows:
            w.writerow(r)
    reg = Registry(tmp_path)
    reg.seed("epoch", [
        {"name": "Claude Opus 4.7", "lab": "Anthropic", "release_date": "2026-04-01", "open_weights": False,
         "aliases": ["claude-opus-4-7", "claude-opus-4-7_max"]},
        {"name": "GPT-5.5", "lab": "OpenAI", "release_date": "2026-05-01", "open_weights": False, "aliases": []},
        {"name": "Qwen 3.7 Max", "lab": "Alibaba", "release_date": "2026-05-19", "open_weights": True, "aliases": []},
    ])
    return reg


def test_norm_key():
    assert norm_key("anthropic/claude-opus-4.7") == norm_key("Claude Opus 4.7") == "claudeopus47"
    assert norm_key("openai/gpt-5.5:free") == "gpt55"


def test_exact_and_alias_matches(tmp_path):
    reg = make(tmp_path)
    res = reg.resolve("arena", ["claude-opus-4-7", "gpt-5.5", "anthropic/claude-opus-4.7"])
    assert set(res.matched.values()) == {"claude-opus-4-7", "gpt-5-5"}
    assert not res.unmatched


def test_near_names_are_not_merged_but_suggested(tmp_path):
    reg = make(tmp_path)
    res = reg.resolve("arena", ["claude-opus-4-7-20260401", "gpt-5.5-mini"])
    assert not res.matched
    sugg = dict(res.unmatched)
    assert sugg[("arena", "claude-opus-4-7-20260401")][0][0] == "claude-opus-4-7"
    assert ("arena", "gpt-5.5-mini") in sugg


def test_reviewed_mapping_wins(tmp_path):
    reg = make(tmp_path, [{"source": "arena", "source_name": "claude-opus-4-7-20260401",
                           "model_id": "claude-opus-4-7", "status": "reviewed", "note": ""}])
    res = reg.resolve("arena", ["claude-opus-4-7-20260401"])
    assert res.matched[("arena", "claude-opus-4-7-20260401")] == "claude-opus-4-7"


def test_rejected_mapping_blocks_exact_match(tmp_path):
    reg = make(tmp_path, [{"source": "arena", "source_name": "gpt-5.5", "model_id": "gpt-5-5",
                           "status": "rejected", "note": "different checkpoint"}])
    res = reg.resolve("arena", ["gpt-5.5"])
    assert ("arena", "gpt-5.5") in res.unmatched
    assert not res.matched


def test_seed_never_merges_distinct_names(tmp_path):
    reg = make(tmp_path)
    reg.seed("aa", [{"name": "Qwen 3.7 Max Preview", "lab": "Alibaba"}])
    assert "qwen-3-7-max-preview" in reg.models and "qwen-3-7-max" in reg.models


def test_auto_matches_are_recorded_and_saved(tmp_path):
    reg = make(tmp_path)
    reg.resolve("arena", ["gpt-5.5"])
    reg.save()
    rows = list(csv.DictReader((tmp_path / "mapping.csv").open()))
    assert {"source": "arena", "source_name": "gpt-5.5", "model_id": "gpt-5-5", "status": "auto_exact", "note": ""} in rows


def test_unmatched_report_lists_every_name(tmp_path):
    reg = make(tmp_path)
    res = reg.resolve("arena", ["mystery-model-x", "gpt-5.5"])
    out = tmp_path / "unmatched.md"
    write_unmatched_report({"arena": res}, {"arena": 2}, out)
    text = out.read_text()
    assert "`mystery-model-x`" in text and "| arena | 2 | 1 | 1 |" in text


def test_spotlight_line_key():
    from pipeline.spotlight import line_key
    assert line_key("GPT-6.3 Astra") == line_key("GPT-6.2 Astra") == "gpt astra"
    assert line_key("GPT-6.3 Astra") != line_key("GPT-6.2 Sol")
    assert line_key("Qwen4-35B-A3B") == "qwen"
