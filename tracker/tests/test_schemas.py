"""Both JSON outputs validate, and the validator rejects broken ones."""
import copy
import json
import tempfile
from pathlib import Path

import pytest
from jsonschema import ValidationError, validate

from pipeline.config import PUBLIC_DATA, SCHEMAS
from pipeline.dry_run import simulate

LATEST = json.loads((SCHEMAS / "latest.schema.json").read_text())
CHANGES = json.loads((SCHEMAS / "changes.schema.json").read_text())


@pytest.fixture(scope="module")
def outputs():
    with tempfile.TemporaryDirectory() as t:
        return simulate(Path(t))


def test_fixture_outputs_validate(outputs):
    s1, s2, ch = outputs
    validate(s1, LATEST)
    validate(s2, LATEST)
    validate(ch, CHANGES)


def test_changes_rejects_unknown_key(outputs):
    bad = copy.deepcopy(outputs[2])
    bad["surprise"] = 1
    with pytest.raises(ValidationError):
        validate(bad, CHANGES)


def test_latest_rejects_bad_tier(outputs):
    bad = copy.deepcopy(outputs[1])
    next(iter(bad["feeds"].values()))["entries"][0]["tier"] = 7
    with pytest.raises(ValidationError):
        validate(bad, LATEST)


@pytest.mark.parametrize("name,schema", [("latest.json", LATEST), ("changes.json", CHANGES)])
def test_committed_outputs_validate(name, schema):
    p = PUBLIC_DATA / name
    if not p.exists():
        pytest.skip("no committed output yet")
    validate(json.loads(p.read_text()), schema)
