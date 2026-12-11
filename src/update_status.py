"""Generate docs/status.json from what exists on disk and from test results.

Every status is computed here. Nothing in status.json is typed in by hand except the
open questions, which are read from docs/open_questions.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"
VERIF = REPORTS / "verification"
REPO_URL = "https://github.com/Hijodeagua/Benchmark---Ai-Analysis"

PHASES = [
    (1, "Data and progress page", [1, 2, 9]),
    (2, "Model", [3, 4, 5, 6]),
    (3, "Figures and write-up", [7, 8, 10]),
    (4, "Refinements (only on TW's go)", []),
]
# Refinements TW has decided not to do. Everything else about a refinement is computed.
SKIPPED_REFINEMENTS = {11: "Skipped on TW's decision."}
FIGURES = [
    ("fig1_raw_vs_shrunken", "Raw scores vs shrunken estimates"),
    ("fig2_pairwise_heatmap", "Probability A beats B"),
    ("fig3_min_detectable_gap", "Minimum detectable gap"),
    ("fig4_ranked_dots", "Ranked dot plot for non-specialists"),
]
COVERAGE_TOLERANCE = 0.03


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def git(*args: str) -> str | None:
    try:
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def source_fingerprint() -> str:
    """Hash of the tracked inputs that determine the results."""
    listed = git("ls-files", "src", "tests", "Makefile", "requirements.txt", "data/raw/manifest.json") or ""
    h = hashlib.sha256()
    for name in sorted(listed.splitlines()):
        p = ROOT / name
        if p.is_file():
            h.update(f"{name}:{sha256(p)}\n".encode())
    return h.hexdigest()


def summarize(checks: list[tuple[bool, str]], started: bool = False) -> tuple[str, str]:
    """checks: (ok, message). done if all ok, in progress if any ok or started."""
    failed = [msg for ok, msg in checks if not ok]
    if not failed:
        return "done", ""
    if any(ok for ok, _ in checks) or started:
        return "in progress", "Missing: " + "; ".join(failed)
    return "not started", ""


def item(rid: int, title: str, status: str, detail: str, evidence: list[Path]) -> dict:
    return {
        "id": rid,
        "title": title,
        "status": status,
        "detail": detail,
        "evidence": [rel(p) for p in evidence if p.exists()],
    }


# ---------------------------------------------------------------- requirements


def req_download() -> dict:
    raw = ROOT / "data" / "raw"
    zip_path, manifest_path, script = raw / "benchmark_data.zip", raw / "manifest.json", ROOT / "src" / "download.py"
    m = read_json(manifest_path) or {}
    hash_ok = zip_path.exists() and m.get("zip", {}).get("sha256") == sha256(zip_path)
    checks = [
        (script.exists(), "src/download.py"),
        (zip_path.exists(), "raw ZIP in data/raw"),
        (bool(m.get("retrieved_at_utc")), "retrieval date in manifest"),
        (bool(m.get("files")) and all("sha256" in f for f in m.get("files", [])), "per-file hashes in manifest"),
        (hash_ok, "ZIP hash matches manifest"),
    ]
    status, detail = summarize(checks)
    if status == "done":
        detail = f"Snapshot retrieved {m['retrieved_at_utc'][:10]}, {len(m['files'])} files, hashes verified."
    return item(1, "Download script with retrieval date and file hashes", status, detail, [script, manifest_path, zip_path])


def req_audit() -> dict:
    audit, aset = REPORTS / "data_audit.md", ROOT / "data" / "processed" / "analysis_set.csv"
    text = audit.read_text() if audit.exists() else ""
    benchmarks: list[str] = []
    rows = 0
    if aset.exists():
        lines = aset.read_text().splitlines()
        header = lines[0].split(",")
        if "benchmark" in header:
            benchmarks = sorted({ln.split(",")[0] for ln in lines[1:] if ln})
            rows = len(lines) - 1
    checks = [
        (audit.exists(), "reports/data_audit.md"),
        ("Chosen benchmarks" in text, "benchmark choice with reasons"),
        (2 <= len(benchmarks) <= 4, "analysis set with 2 to 4 benchmarks"),
    ]
    status, detail = summarize(checks)
    if status == "done":
        detail = f"{len(benchmarks)} benchmarks chosen ({', '.join(benchmarks)}), {rows} model rows."
    return item(2, "Data audit and benchmark choice", status, detail, [audit, aset, ROOT / "src" / "audit.py"])


def req_table(rid: int, title: str, script: str, tables: list[str]) -> dict:
    script_path = ROOT / "src" / script
    paths = [REPORTS / "tables" / t for t in tables]
    checks = [(p.exists() and p.stat().st_size > 0, rel(p)) for p in paths]
    status, detail = summarize(checks, started=script_path.exists())
    return item(rid, title, status, detail, [script_path, *paths])


def req_figures() -> dict:
    figdir = REPORTS / "figures"
    png = {p.stem for p in figdir.glob("*.png")}
    svg = {p.stem for p in figdir.glob("*.svg")}
    expected = {stem for stem, _ in FIGURES}
    checks = [
        (png == expected, f"exactly four PNG files ({len(png)} found)"),
        (svg == expected, f"exactly four SVG files ({len(svg)} found)"),
    ]
    status, detail = summarize(checks, started=bool(png | svg) or (ROOT / "src" / "figures.py").exists())
    return item(7, "Four figures, PNG and SVG", status, detail, sorted(figdir.glob("*.png")) + sorted(figdir.glob("*.svg")))


def req_writeup() -> dict:
    path = REPORTS / "writeup.md"
    if not path.exists():
        status, detail = summarize([(False, "reports/writeup.md")], started=(ROOT / "src" / "writeup.py").exists())
        return item(8, "Write-up, 800 to 1,200 words, no em dashes", status, detail, [])
    text = path.read_text()
    words = len(re.findall(r"\b[\w'%.,-]+\b", re.sub(r"[#*`|_>]", " ", text)))
    checks = [
        (800 <= words <= 1200, f"800 to 1,200 words (now {words})"),
        ("—" not in text, "no em dashes"),
        (bool(re.search(r"^#+ .*limitations", text, re.I | re.M)), "limitations section"),
    ]
    status, detail = summarize(checks, started=True)
    if status == "done":
        detail = f"{words} words."
    return item(8, "Write-up, 800 to 1,200 words, no em dashes", status, detail, [path])


EXTERNAL_LOAD = re.compile(
    r"""<script[^>]+src=|<link[^>]+stylesheet|<(link|img|source)[^>]+(href|src)=["']https?:|<iframe|@import|url\(\s*["']?https?:|fetch\(\s*["']https?:""",
    re.I,
)


def req_progress_page() -> dict:
    index, script = DOCS / "index.html", ROOT / "src" / "update_status.py"
    html = index.read_text() if index.exists() else ""
    checks = [
        (index.exists(), "docs/index.html"),
        (script.exists(), "src/update_status.py"),
        ("status.json" in html and "fetch(" in html, "page loads status.json"),
        (bool(html) and not EXTERNAL_LOAD.search(html), "no external resources"),
        ('name="viewport"' in html, "mobile viewport"),
    ]
    status, detail = summarize(checks)
    if status == "done":
        detail = "Single self-contained file, reads status.json, no external resources."
    return item(9, "Progress page generated from real outputs", status, detail, [index, script, DOCS / "status.json"])


def req_readme() -> dict:
    readme, reqs, makefile = ROOT / "README.md", ROOT / "requirements.txt", ROOT / "Makefile"
    text = readme.read_text() if readme.exists() else ""
    pins = [ln for ln in (reqs.read_text().splitlines() if reqs.exists() else []) if ln.strip() and not ln.strip().startswith("#")]
    make = makefile.read_text() if makefile.exists() else ""
    stages = ["download.py", "audit.py", "variance.py", "model.py", "figures.py", "writeup.py"]
    missing = [s for s in stages if s not in make or not (ROOT / "src" / s).exists()]
    checks = [
        ("make all" in text, "one-command reproduce in README"),
        (bool(pins) and all("==" in ln for ln in pins), "pinned dependencies"),
        ("Published online at epoch.ai" in text, "Epoch AI citation"),
        (not missing, "make all covers every stage (not yet: " + ", ".join(missing) + ")"),
    ]
    status, detail = summarize(checks)
    if status == "done":
        detail = f"make all runs {len(stages)} stages, {len(pins)} pinned packages."
    return item(10, "README: one command, pinned dependencies, citation", status, detail, [readme, reqs, makefile])


def refinements(tests: dict) -> list[dict]:
    """Phase 4. Refinement 11 is TW's to call; refinement 12 is checked like a requirement."""
    out = [{"id": 11, "title": "Cross-benchmark model", "status": "skipped" if 11 in SKIPPED_REFINEMENTS else "not started",
            "detail": SKIPPED_REFINEMENTS.get(11, ""), "evidence": []}]
    path = REPORTS / "writeup_plain.md"
    title = "300-word write-up for non-specialists"
    if not path.exists():
        return out + [item(12, title, "not started", "", [])]
    text = path.read_text()
    words = len(text.split())
    traced = tests.get("test_writeup_numbers", {})
    checks = [
        (270 <= words <= 330, f"about 300 words (now {words})"),
        ("\u2014" not in text, "no em dashes"),
        ("figures/fig4_ranked_dots.png" in text, "built around figure 4"),
        (traced.get("passed", 0) > 0 and traced.get("failed", 1) == 0, "number-tracing tests pass"),
    ]
    status, detail = summarize(checks, started=True)
    if status == "done":
        detail = f"{words} words, built around figure 4, numbers traced like the main write-up."
    return out + [item(12, title, status, detail, [path])]


def requirements() -> list[dict]:
    return [
        req_download(),
        req_audit(),
        req_table(3, "Run-to-run and question-sampling variance, estimated separately", "variance.py", ["variance_components.csv"]),
        req_table(4, "Hierarchical model with posterior means and 90% intervals", "model.py", ["posterior_summary.csv"]),
        req_table(5, "Raw vs shrunken ranking and adjacent-pair probabilities", "model.py", ["ranking_comparison.csv", "adjacent_pairs.csv"]),
        req_table(6, "Minimum detectable gap as a curve over N", "variance.py", ["min_detectable_gap.csv"]),
        req_figures(),
        req_writeup(),
        req_progress_page(),
        req_readme(),
    ]


# ---------------------------------------------------------------- verification


def run_pytest() -> dict[str, dict[str, int]]:
    """Run the test suite; return per-file counts of passed / failed / skipped."""
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "junit.xml"
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests", f"--junitxml={xml}", "-p", "no:cacheprovider"],
            cwd=ROOT, capture_output=True, text=True,
        )
        if not xml.exists():
            return {}
        out: dict[str, dict[str, int]] = {}
        for case in ET.parse(xml).getroot().iter("testcase"):
            name = case.get("classname", "").split(".")[-1]
            rec = out.setdefault(name, {"passed": 0, "failed": 0, "skipped": 0})
            if case.find("failure") is not None or case.find("error") is not None:
                rec["failed"] += 1
            elif case.find("skipped") is not None:
                rec["skipped"] += 1
            else:
                rec["passed"] += 1
        return out


def from_tests(tests: dict, module: str) -> tuple[str, str]:
    rec = tests.get(module)
    if not rec or rec["passed"] + rec["failed"] == 0:
        return "not run", ""
    if rec["failed"]:
        return "fail", f"{rec['failed']} of {rec['passed'] + rec['failed']} tests failed."
    return "pass", f"{rec['passed']} tests passed."


def verification(tests: dict, reqs: list[dict]) -> list[dict]:
    done = {r["id"]: r["status"] == "done" for r in reqs}
    out = []

    m = read_json(VERIF / "fresh_clone.json")
    if not m or not done[8]:
        s, d = "not run", ""
    elif m.get("fingerprint") != source_fingerprint():
        s, d = "not run", "Sources changed since the last fresh-clone run."
    else:
        s, d = ("pass" if m.get("passed") else "fail"), f"Fresh clone of {m.get('commit', '?')} ran make all."
    out.append({"id": 1, "title": "make all runs clean from a fresh clone", "status": s, "detail": d})

    m = read_json(VERIF / "diagnostics.json")
    if not m or not (REPORTS / "model_diagnostics.md").exists():
        s, d = "not run", ""
    else:
        ok = m["max_rhat"] < 1.01 and m["divergences"] == 0
        s, d = ("pass" if ok else "fail"), f"Max R-hat {m['max_rhat']:.3f}, {m['divergences']} divergences."
    out.append({"id": 2, "title": "Sampler diagnostics: R-hat below 1.01, no divergences", "status": s, "detail": d})

    m = read_json(VERIF / "simulation_coverage.json")
    if not m:
        s, d = "not run", ""
    else:
        ok = abs(m["coverage"] - 0.90) <= COVERAGE_TOLERANCE
        s, d = ("pass" if ok else "fail"), f"90% intervals covered the truth {m['coverage']:.1%} of the time."
    out.append({"id": 3, "title": "Simulation: 90% intervals cover about 90%", "status": s, "detail": d})

    s, d = from_tests(tests, "test_shrinkage")
    out.append({"id": 4, "title": "Shrinkage sanity test", "status": s, "detail": d})

    m = read_json(VERIF / "progress_page.json")
    index = DOCS / "index.html"
    if not m or not index.exists():
        s, d = "not run", ""
    elif m.get("index_sha256") != sha256(index):
        s, d = "not run", "Page changed since the last check."
    else:
        s = "pass" if m.get("passed") else "fail"
        d = f"Rendered at {m.get('viewport_width')}px, {m.get('console_errors')} console errors, {m.get('done_items_checked')} done items matched to files."
    out.append({"id": 5, "title": "Progress page renders at 390px with no console errors", "status": s, "detail": d})

    s, d = from_tests(tests, "test_writeup_numbers")
    out.append({"id": 6, "title": "Every number in the write-up traces to an output file", "status": s, "detail": d})
    return out


# ---------------------------------------------------------------- assembly


def phase_summary(reqs: list[dict], questions: list[dict], refs: list[dict]) -> dict:
    status = {r["id"]: r["status"] for r in reqs}
    phases = []
    for num, name, ids in PHASES:
        if not ids:
            # refinements: on hold until one is started, done when each is done or skipped
            states = {r["status"] for r in refs}
            st = "done" if states <= {"done", "skipped"} and "done" in states else "on hold" if states <= {"not started", "skipped"} else "in progress"
        elif all(status[i] == "done" for i in ids):
            st = "done"
        elif any(status[i] != "not started" for i in ids):
            st = "in progress"
        else:
            st = "not started"
        phases.append({"number": num, "name": name, "status": st})
    current = next((p for p in phases if p["status"] in ("in progress", "not started")), phases[-1])
    blocking = [q for q in questions if q.get("blocking")]
    prev_done = all(p["status"] == "done" for p in phases if p["number"] < current["number"])
    if blocking and current["status"] == "not started" and prev_done and current["number"] > 1:
        label = f"Phase {current['number'] - 1} done. Waiting on TW before Phase {current['number']} ({current['name']})."
        state = "waiting"
    elif blocking:
        label = f"Phase {current['number']}: {current['name']}. {current['status'].capitalize()}, with questions waiting on TW."
        state = "waiting"
    elif current["status"] == "on hold":
        label = "Hard requirements done. Refinements wait for TW's go."
        state = "waiting"
    elif all(p["status"] == "done" for p in phases):
        skipped = [str(r["id"]) for r in refs if r["status"] == "skipped"]
        label = "All four phases done." + (f" Refinement {', '.join(skipped)} skipped on TW's decision." if skipped else "")
        state = "done"
    else:
        label = f"Phase {current['number']}: {current['name']}. {current['status'].capitalize()}."
        state = current["status"]
    return {"current": current["number"], "state": state, "label": label, "phases": phases}


def sync_figures() -> list[dict]:
    """Copy PNGs into docs/ so the page can show them when served from /docs."""
    dest = DOCS / "figures"
    out = []
    for stem, title in FIGURES:
        src = REPORTS / "figures" / f"{stem}.png"
        if src.exists():
            dest.mkdir(exist_ok=True)
            shutil.copyfile(src, dest / src.name)
        out.append({"title": title, "path": f"figures/{stem}.png", "exists": (dest / f"{stem}.png").exists()})
    return out


def build(run_tests: bool = True) -> dict:
    tests = run_pytest() if run_tests else {}
    reqs = requirements()
    refs = refinements(tests)
    questions = read_json(DOCS / "open_questions.json") or []
    results = read_json(REPORTS / "results.json") or {}
    totals = {k: sum(r[k] for r in tests.values()) for k in ("passed", "failed", "skipped")}
    return {
        "project": "Benchmark uncertainty analysis",
        "repo_url": REPO_URL,
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": {
            "hash": git("rev-parse", "--short", "HEAD") or "none (first commit)",
            "note": "HEAD when this file was generated. The commit that contains this file is its child.",
        },
        "phase": phase_summary(reqs, questions, refs),
        "requirements": reqs,
        "refinements": refs,
        "verification": verification(tests, reqs),
        "tests": totals,
        "headline_numbers": results.get("headline", []),
        "open_questions": questions,
        "figures": sync_figures(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-tests", action="store_true", help="skip running pytest (test-based checks show as not run)")
    ap.add_argument("--fingerprint", action="store_true", help="print the source fingerprint and exit")
    args = ap.parse_args()
    if args.fingerprint:
        print(source_fingerprint())
        return 0
    DOCS.mkdir(exist_ok=True)
    out = DOCS / "status.json"
    if not out.exists():
        out.write_text("{}\n")  # so the page requirement sees the file it is about to describe
    status = build(run_tests=not args.no_tests)
    out.write_text(json.dumps(status, indent=2) + "\n")
    done = sum(r["status"] == "done" for r in status["requirements"])
    print(f"wrote docs/status.json: {status['phase']['label']} {done}/10 requirements done, tests {status['tests']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
