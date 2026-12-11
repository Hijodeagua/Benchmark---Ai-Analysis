"""Verification check 1: `make all` from a fresh clone.

Clones the remote at the current HEAD into a temporary directory, runs `make all` there
with a new virtual environment, and compares what it regenerates with what is committed.
Writes reports/verification/fresh_clone.json, which src/update_status.py reads.

Passes when `make all` exits 0, the tests pass, and both write-ups, the explainer notes,
results.json, the trace table and all eight figure files come out byte for byte as committed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from update_status import ROOT, VERIF, git, source_fingerprint

MUST_MATCH = ["reports/writeup.md", "reports/writeup_plain.md", "reports/explainer_notes.md", "reports/results.json", "reports/tables/writeup_numbers.csv", "reports/figures/"]
# rewritten on every run with a timestamp and the HEAD it was generated at
EXPECTED_TO_CHANGE = {"docs/status.json"}


def run(cmd: list[str], cwd: Path, log=None, env=None) -> int:
    return subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", default=None, help="what to clone (default: the origin remote)")
    ap.add_argument("--keep", default=None, help="clone into this directory and leave it there")
    args = ap.parse_args()

    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        sys.exit("working tree has uncommitted changes: commit first, the check runs on a commit")
    source = args.source or git("remote", "get-url", "origin")

    tmp = Path(args.keep) if args.keep else Path(tempfile.mkdtemp(prefix="fresh-clone-"))
    tmp.mkdir(parents=True, exist_ok=True)
    clone = tmp / "repo"
    if run(["git", "clone", "--quiet", source, str(clone)], cwd=tmp) or run(["git", "checkout", "--quiet", commit], cwd=clone):
        sys.exit(f"could not clone {source} at {commit[:7]}: is the commit pushed?")

    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}
    started = time.time()
    with (tmp / "make_all.log").open("w") as log:
        code = run(["make", "all"], cwd=clone, log=log, env=env)
    minutes = (time.time() - started) / 60

    changed = sorted(line[3:] for line in subprocess.run(["git", "status", "--porcelain"], cwd=clone, capture_output=True, text=True).stdout.splitlines())
    differing = [f for f in changed if any(f == m or f.startswith(m) for m in MUST_MATCH)]
    status = json.loads((clone / "docs" / "status.json").read_text()) if (clone / "docs" / "status.json").exists() else {}
    tests = status.get("tests", {})
    passed = code == 0 and not differing and tests.get("failed", 1) == 0 and tests.get("passed", 0) > 0

    VERIF.mkdir(parents=True, exist_ok=True)
    out = {
        "passed": passed,
        "commit": commit[:7],
        "fingerprint": source_fingerprint(),
        "source": "origin remote" if not args.source else "local path",
        "make_all_exit_code": code,
        "minutes": round(minutes, 1),
        "tests_in_clone": tests,
        "outputs_compared": MUST_MATCH,
        "outputs_that_differ": differing,
        "other_tracked_files_changed": [f for f in changed if f not in differing and f not in EXPECTED_TO_CHANGE],
        "python": sys.version.split()[0],
        "ran_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (VERIF / "fresh_clone.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    print(f"log: {tmp / 'make_all.log'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
