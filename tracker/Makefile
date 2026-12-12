# AI model tracker. `make all` = install, test, run the pipeline, build the page.
# Set AA_API_KEY to include Artificial Analysis; without it that source is skipped and reported.
PYTHON ?= python3
VENV := .venv
PY := $(VENV)/bin/python

.PHONY: all setup test pipeline offline web web-check dry-run clean

all: setup test pipeline web

setup: $(VENV)/.installed

$(VENV)/.installed: requirements.txt
	test -x $(PY) || $(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --quiet -r requirements.txt
	touch $@

test: setup
	$(PY) -m pytest -q tests

# Pull all sources, write data/snapshots/<today>.json, public/data/latest.json and changes.json.
# Exit code 2 means a source's schema changed (outputs are still written from cache).
pipeline: setup
	$(PY) -m pipeline.run

# Rebuild outputs from cached payloads only (no network).
offline: setup
	$(PY) -m pipeline.run --offline

# Two-day dry run on fixtures with planted differences (verification check 3).
dry-run: setup
	$(PY) -m pipeline.dry_run

web:
	cd web && npm ci --no-audit --no-fund && npm run build

# Browser check at 390px: console errors and off-site requests (verification check 4).
web-check: web
	node web/check_page.mjs

clean:
	rm -rf $(VENV) web/node_modules web/.next web/out .pytest_cache
