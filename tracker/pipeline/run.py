"""Nightly entry point.

  python -m pipeline.run [--date YYYY-MM-DD] [--offline] [--epoch-zip PATH]

Exit codes: 0 ok (failed or skipped sources are reported, not fatal);
            2 a source's schema changed (outputs still written from cache).
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import datetime, timezone

from jsonschema import validate

from pipeline import build, changes
from pipeline.config import CACHE, PUBLIC_DATA, SCHEMAS, SNAPSHOTS, SOURCES
from pipeline.sources import SchemaChanged, SourceSkipped, SourceUnavailable, aa, arena, epoch, openrouter
from pipeline.sources.http import now_iso

ADAPTERS = {"arena": arena.fetch, "epoch": epoch.fetch, "aa": aa.fetch, "openrouter": openrouter.fetch}


def dump(obj, path, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, separators=(",", ":"), ensure_ascii=False) if compact else \
        json.dumps(obj, indent=1, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def gather(offline: bool = False, epoch_zip: str | None = None, only_cache: set | None = None):
    """Fetch every source, falling back to yesterday's cache on failure."""
    payloads, statuses, schema_errors = {}, {}, []
    for sid, fn in ADAPTERS.items():
        cache_path = CACHE / f"{sid}.json"
        cached = load(cache_path)
        status = {"status": "ok", "message": "", "retrieved_at": None, "sha256": None,
                  "data_as_of": None, "last_success": None, "notes": []}
        try:
            if offline or (only_cache and sid in only_cache):
                raise SourceUnavailable("offline run: using cache")
            p = fn(epoch_zip) if (sid == "epoch" and epoch_zip) else fn()
            dump(p, cache_path, compact=True)
            payloads[sid] = p
        except SourceSkipped as e:
            status.update(status="skipped", message=str(e))
            payloads[sid] = cached
        except SourceUnavailable as e:
            status.update(status="failed", message=str(e))
            payloads[sid] = cached
        except SchemaChanged as e:
            status.update(status="schema_changed", message=str(e))
            schema_errors.append(f"{sid}: {e}")
            payloads[sid] = cached
        except Exception as e:  # unexpected adapter bug: treat like a schema change, loudly
            status.update(status="schema_changed", message=f"{type(e).__name__}: {e}")
            schema_errors.append(f"{sid}: {traceback.format_exc()}")
            payloads[sid] = cached
        p = payloads[sid]
        if p:
            status.update(retrieved_at=p.get("retrieved_at"), sha256=p.get("sha256"),
                          data_as_of=p.get("data_as_of"), notes=p.get("notes", []),
                          last_success=(p.get("retrieved_at") or "")[:10] or None)
            if status["status"] != "ok":
                status["message"] += f" (showing cached data from {status['last_success']})"
        elif status["status"] != "ok":
            status["message"] += " (no cached data)"
        statuses[sid] = status
    return payloads, statuses, schema_errors


def previous_snapshot(date: str):
    files = sorted(p for p in SNAPSHOTS.glob("*.json") if p.stem < date)
    return load(files[-1]) if files else None


def run(date: str | None = None, offline=False, epoch_zip=None, only_cache=None) -> int:
    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    gen = now_iso()
    payloads, statuses, schema_errors = gather(offline, epoch_zip, only_cache)
    for sid, s in statuses.items():
        print(f"[{sid}] {s['status']}{': ' + s['message'] if s['message'] else ''}")
    snap = build.build_snapshot(payloads, statuses, date, gen)
    ch = changes.compute(snap, previous_snapshot(date), gen)
    validate(snap, load(SCHEMAS / "latest.schema.json"))
    validate(ch, load(SCHEMAS / "changes.schema.json"))
    dump(snap, SNAPSHOTS / f"{date}.json", compact=True)
    dump(snap, PUBLIC_DATA / "latest.json", compact=True)
    dump(ch, PUBLIC_DATA / "changes.json")
    print(f"wrote snapshot {date}: {len(snap['models'])} models, changes {ch['counts']}")
    if schema_errors:
        print("SCHEMA CHANGED:\n" + "\n".join(schema_errors), file=sys.stderr)
        (CACHE.parent / "schema_errors.txt").write_text("\n".join(schema_errors) + "\n", encoding="utf-8")
        return 2
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--offline", action="store_true", help="use cached payloads only")
    ap.add_argument("--epoch-zip", help="read the Epoch ZIP from a local file instead of downloading")
    a = ap.parse_args()
    sys.exit(run(a.date, a.offline, a.epoch_zip))


if __name__ == "__main__":
    main()
