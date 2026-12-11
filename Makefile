# One command: `make all` sets up the environment and regenerates every output.
PYTHON ?= python3
VENV := .venv
PY := $(VENV)/bin/python

.PHONY: all setup data audit status test check-page refresh clean

# Phase 1 pipeline. Later stages (variance, model, figures, writeup) are added here as they are built.
all: setup data audit status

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

# Runs the tests and rewrites docs/status.json from what exists on disk.
status: setup
	$(PY) src/update_status.py

test: setup
	$(PY) -m pytest -q tests

# Optional browser check of the progress page. Needs Node with Playwright.
check-page:
	node tests/check_progress_page.js
	$(PY) src/update_status.py

# Pull the current ZIP from Epoch. Results will then differ from the committed reports.
refresh: setup
	$(PY) src/download.py --refresh

clean:
	rm -rf $(VENV) data/raw/benchmark_data .pytest_cache
