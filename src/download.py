"""Fetch Epoch AI's benchmark data ZIP, record provenance, and extract it.

Default: use the snapshot committed in data/raw/ (verified against the manifest),
so every number in the reports is reproducible. `--refresh` downloads the current
ZIP from Epoch and rewrites the manifest; Epoch updates the file daily, so results
will then differ from the committed reports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = "https://epoch.ai/data/benchmark_data.zip"
LANDING_PAGE = "https://epoch.ai/benchmarks/use-this-data"
LICENSE = "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)"

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ZIP_PATH = RAW / "benchmark_data.zip"
EXTRACT_DIR = RAW / "benchmark_data"
MANIFEST = RAW / "manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "benchmark-uncertainty-analysis"})
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as out:
        shutil.copyfileobj(resp, out)
        headers = {k.lower(): v for k, v in resp.headers.items()}
    tmp.replace(dest)
    return {k: headers.get(k) for k in ("last-modified", "etag", "content-length")}


def extract(zip_path: Path, dest: Path) -> list[dict]:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    root = dest.resolve()
    files = []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = (dest / info.filename).resolve()
            if root not in target.parents:
                raise RuntimeError(f"unsafe path in archive: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as out:
                shutil.copyfileobj(src, out)
            files.append({"path": info.filename, "bytes": info.file_size, "sha256": sha256(target)})
    return sorted(files, key=lambda f: f["path"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true", help="download the current ZIP and rewrite the manifest")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    if args.refresh or not ZIP_PATH.exists():
        headers = fetch(SOURCE_URL, ZIP_PATH)
        files = extract(ZIP_PATH, EXTRACT_DIR)
        manifest = {
            "source_url": SOURCE_URL,
            "landing_page": LANDING_PAGE,
            "license": LICENSE,
            "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "http_headers": headers,
            "zip": {"path": ZIP_PATH.name, "bytes": ZIP_PATH.stat().st_size, "sha256": sha256(ZIP_PATH)},
            "files": files,
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"downloaded {SOURCE_URL} ({manifest['zip']['bytes']:,} bytes, {len(files)} files)")
        return 0

    if not MANIFEST.exists():
        print("data/raw/benchmark_data.zip exists without a manifest; run with --refresh", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST.read_text())
    digest = sha256(ZIP_PATH)
    if digest != manifest["zip"]["sha256"]:
        print("snapshot hash does not match manifest; raw data was modified", file=sys.stderr)
        return 1
    files = extract(ZIP_PATH, EXTRACT_DIR)
    if files != manifest["files"]:
        print("extracted files do not match manifest", file=sys.stderr)
        return 1
    print(f"using pinned snapshot retrieved {manifest['retrieved_at_utc']} ({len(files)} files, hashes verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
