"""Every number in the two write-ups and the explainer notes traces to an output file.

The chain is: document = template + placeholders; each placeholder is a path into
reports/results.json; results.json is what summarize.collect() builds from reports/tables.
Each link is tested here, plus the length and style limits on the two write-ups. The one
input that is not a result is the byline (author and date), a constant in src/writeup.py.
"""
import csv
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
sys.path.insert(0, str(ROOT / "src"))

import summarize  # noqa: E402
import writeup  # noqa: E402

RESULTS = json.loads((REPORTS / "results.json").read_text())
DOCS = list(writeup.DOCUMENTS.items())
# number words that state an assumption or a definition (one run, two models, half the true count), not a result
NUMBER_WORDS = r"\b(three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|hundred|thousand|third|thirds|quarter|quarters|twice|double|dozen)\b"


def skeleton(template: str) -> str:
    """The template with everything that is allowed to carry a digit removed."""
    t = re.sub(r"\{\w+\}", "", template)                      # placeholders
    t = re.sub(r"`[^`]*`", "", t)                             # formulas and file names
    t = re.sub(r"\(figures/fig\d_\w+\.png\)", "", t)          # figure files
    return re.sub(r"Figure \d", "", t)                        # figure references


def test_results_json_is_what_the_tables_give():
    fresh = json.loads(json.dumps(summarize.collect()))
    assert fresh == RESULTS


@pytest.mark.parametrize("name,template", DOCS)
def test_templates_contain_no_typed_numbers(name, template):
    body = skeleton(template)
    assert not re.findall(r"\d", body), f"typed digits in the {name} template"
    assert not re.findall(NUMBER_WORDS, body, re.I), f"result written as a number word in the {name} template"


@pytest.mark.parametrize("name,template", DOCS)
def test_documents_on_disk_are_the_rendered_templates(name, template):
    text, _ = writeup.render(template, RESULTS)
    assert (REPORTS / name).read_text() == text


def test_trace_table_resolves_to_results_json():
    rows = list(csv.DictReader(writeup.TRACE.open()))
    assert rows
    for r in rows:
        if r["source"].startswith("src/writeup.py: BYLINE/"):
            value = writeup.BYLINE[r["source"].rsplit("/", 1)[1]]
        else:
            value = writeup.resolve(RESULTS, r["source"].removeprefix("reports/results.json: "))
        assert writeup.FORMATS[r["format"]](value) == r["text"], r["placeholder"]
        assert r["text"] in (ROOT / r["document"]).read_text(), r["placeholder"]
    for name, template in DOCS:
        used = set(re.findall(r"\{(\w+)\}", template))
        assert used == {r["placeholder"] for r in rows if r["document"] == f"reports/{name}"}


def test_writeup_length_and_style():
    text = (REPORTS / "writeup.md").read_text()
    assert 800 <= len(text.split()) <= 1200                    # widest count: markup, table and captions included
    prose = "\n".join(ln for ln in text.splitlines() if not ln.startswith(("|", "![")))
    assert len(prose.split()) >= 800                           # narrowest count: prose only
    assert "—" not in text
    assert re.search(r"^## Limitations", text, re.M)
    figures = re.findall(r"\(figures/(\w+\.png)\)", text)
    assert len(figures) == 4 and len(set(figures)) == 4
    assert all((REPORTS / "figures" / f).exists() for f in figures)


JARGON = r"posterior|hierarch|logit|varian|standard error|standard deviation|pooling|shrink|bayes|interval|correlat|binomial|quantile|percentile|significan|hypothes|p-value|sigma"


def test_plain_writeup_length_and_style():
    text = (REPORTS / "writeup_plain.md").read_text()
    assert 270 <= len(text.split()) <= 330                     # "about 300 words", markup included
    assert "\u2014" not in text
    assert not re.findall(JARGON, text, re.I)
    assert not re.findall(r"[=^`<>]|sqrt", text)               # no formulas
    assert re.findall(r"\(figures/(\w+\.png)\)", text) == ["fig4_ranked_dots.png"]


def test_both_writeups_carry_the_byline():
    byline = f"*{writeup.BYLINE['author']}, {writeup.FORMATS['date'](writeup.BYLINE['date'])}*"
    for name in ("writeup.md", "writeup_plain.md"):
        lines = [ln for ln in (REPORTS / name).read_text().splitlines() if ln.strip()]
        assert lines[0].startswith("# ") and lines[1] == byline, name


def test_plain_run_to_run_figure_holds_for_the_lower_bound_too():
    v = RESULTS["benchmarks"]["gpqa_diamond"]["variance"]
    assert writeup.FORMATS["pts0"](v["run_sd_est"]) == writeup.FORMATS["pts0"](v["run_sd_lower"])


def test_minimum_detectable_gap_is_defined_the_same_way_everywhere():
    definition = "observed score gap at which the probability that the higher-scoring model is truly better reaches"
    assert definition in (REPORTS / "writeup.md").read_text()
    assert definition in (REPORTS / "model_diagnostics.md").read_text()
    assert definition in (ROOT / "src" / "figures.py").read_text()
