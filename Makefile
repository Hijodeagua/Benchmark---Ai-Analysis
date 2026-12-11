# One command: `make all` sets up the environment and regenerates every output.
PYTHON ?= python3
VENV := .venv
PY := $(VENV)/bin/python

.PHONY: all setup data audit variance model simulate summary figures writeup status test check-page fresh-clone refresh clean

all: setup data audit variance model simulate summary figures writeup status

setup: $(VENV)/.installed

$(VENV)/.installed: requirements.txt
	test -x $(PY) || $(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --quiet -r requirements.txt
	touch $@

# Verifies and extracts the committed snapshot. No network needed.
data: setup
	$(PY) src/download.py

audit: data
	$(PY) src/audit.py

# Run-to-run vs question-sampling variance, minimum detectable gap.
variance: audit
	$(PY) src/variance.py

# Hierarchical model: trend comparison, main fits, sensitivity and robustness refits. About 6 minutes on 4 cores.
model: variance
	$(PY) src/model.py

# Simulation check of interval coverage. About 9 minutes on 4 cores.
simulate: model
	$(PY) src/simulate.py

# reports/results.json and reports/model_diagnostics.md
summary: simulate
	$(PY) src/summarize.py

figures: summary
	$(PY) src/figures.py

# reports/writeup.md and reports/explainer_notes.md, filled in from reports/results.json
writeup: figures
	$(PY) src/writeup.py

# Runs the tests and rewrites docs/status.json from what exists on disk.
status: writeup
	$(PY) src/update_status.py

test: setup
	$(PY) -m pytest -q tests

# Optional browser check of the progress page. Needs Node with Playwright.
check-page:
	node tests/check_progress_page.js
	$(PY) src/update_status.py

# Verification check 1: clone the pushed commit into a temporary directory, run `make all` there with a new
# virtual environment, and compare what it regenerates with what is committed. About 20 minutes.
fresh-clone:
	$(PY) src/fresh_clone.py
	$(PY) src/update_status.py

# Pull the current ZIP from Epoch. Results will then differ from the committed reports.
refresh: setup
	$(PY) src/download.py --refresh

clean:
	rm -rf $(VENV) data/raw/benchmark_data .pytest_cache
