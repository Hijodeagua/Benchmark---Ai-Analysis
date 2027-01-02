"""Model registry: one canonical record per model, and the name mapping.

Rules
- data/registry/models.csv holds canonical records (model_id, name, lab,
  release_date, open_weights, family). New records are seeded from the
  metadata sources (Epoch, then Artificial Analysis); seeding adds records,
  it never merges two names.
- data/registry/mapping.csv maps (source, source_name) -> model_id.
  status = seed      : record created from a metadata source
           seed_alias: another name the metadata source lists for that record
           reviewed  : a person confirmed it
           auto_exact: names are identical after lowercasing and dropping
                       punctuation and any "org/" prefix (logged for review)
           rejected  : a person said these are different models
- Anything else is unmatched: it gets a provisional id, is listed in
  reports/unmatched.md with fuzzy suggestions, and is never merged.
"""
from __future__ import annotations

import csv
import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

from pipeline.config import REGISTRY, REPORTS

MODEL_FIELDS = ["model_id", "name", "lab", "release_date", "open_weights", "family"]
MAP_FIELDS = ["source", "source_name", "model_id", "status", "note"]
SEED_SOURCES = ("epoch", "aa")


def norm_key(name: str) -> str:
    s = str(name).strip().lower()
    if "/" in s:
        s = s.split("/", 1)[1]
    s = s.split(":")[0]  # openrouter variants like ':free'
    return re.sub(r"[^a-z0-9]", "", s)


VARIANT_TOKENS = r"(thinking|non-thinking|reasoning|non-reasoning|instruct|chat|preview|exp|experimental|high|low|medium|max|xhigh|minimal|beta)"


def variant_key(name: str) -> str:
    """Name with effort/mode qualifiers and dates removed. Used only to flag
    likely variants in the review report, never to merge."""
    s = str(name).strip().lower()
    if "/" in s:
        s = s.split("/", 1)[1]
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[-_ ]?(20\d{6}|20\d{2}-\d{2}-\d{2}|\d{4})(?=$|[-_ ])", " ", s)
    prev = None
    while prev != s:
        prev = s
        s = re.sub(rf"[-_ ]+{VARIANT_TOKENS}(-\d+k)?\s*$", "", s.strip())
    return re.sub(r"[^a-z0-9]", "", s)


def slugify(name: str) -> str:
    s = str(name).strip().lower()
    if "/" in s:
        s = s.split("/", 1)[1]
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def family_of(name: str) -> str:
    words = re.split(r"[\s\-_]+", str(name).strip())
    fam = []
    for w in words:
        if re.search(r"\d", w):
            break
        fam.append(w)
    return " ".join(fam) or (words[0] if words else "")


def _parse_bool(v):
    if v in (True, False, None):
        return v
    s = str(v).strip().lower()
    return True if s == "true" else False if s == "false" else None


@dataclass
class Resolution:
    matched: dict = field(default_factory=dict)      # (source, name) -> model_id
    unmatched: dict = field(default_factory=dict)    # (source, name) -> [suggestions]
    new_auto: list = field(default_factory=list)     # mapping rows added this run
    variants: dict = field(default_factory=dict)     # (source, name) -> model_id, same name minus effort/date


class Registry:
    def __init__(self, root: Path = REGISTRY):
        self.root = root
        self.models: dict[str, dict] = {}
        self.mapping: dict[tuple, dict] = {}
        self.load()

    # ---------- io ----------
    def load(self):
        mp = self.root / "models.csv"
        if mp.exists():
            with mp.open(newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    r["open_weights"] = _parse_bool(r.get("open_weights"))
                    self.models[r["model_id"]] = r
        pp = self.root / "mapping.csv"
        if pp.exists():
            with pp.open(newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    self.mapping[(r["source"], r["source_name"])] = r

    def save(self):
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / "models.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, MODEL_FIELDS)
            w.writeheader()
            for mid in sorted(self.models):
                r = dict(self.models[mid])
                r["open_weights"] = "" if r.get("open_weights") is None else str(r["open_weights"]).lower()
                w.writerow({k: r.get(k) or "" for k in MODEL_FIELDS})
        with (self.root / "mapping.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, MAP_FIELDS)
            w.writeheader()
            for k in sorted(self.mapping):
                w.writerow({f: self.mapping[k].get(f, "") for f in MAP_FIELDS})

    # ---------- seeding ----------
    def seed(self, source: str, meta: list[dict]):
        """Add canonical records for a metadata source's models. Never merges."""
        for m in meta:
            name = m["name"]
            key = (source, name)
            mid = None
            if key in self.mapping and self.mapping[key]["status"] != "rejected":
                mid = self.mapping[key]["model_id"]
            else:
                mid = self._exact(name, m.get("aliases", []))
            if mid is None:
                mid = slugify(name)
                base, i = mid, 2
                while mid in self.models:
                    mid, i = f"{base}-{i}", i + 1
                self.models[mid] = {"model_id": mid, "name": name, "lab": m.get("lab") or "",
                                    "release_date": m.get("release_date") or "",
                                    "open_weights": m.get("open_weights"), "family": family_of(name)}
                status = "seed"
            else:
                status = "auto_exact"
            if key not in self.mapping:
                self.mapping[key] = {"source": source, "source_name": name, "model_id": mid,
                                     "status": status, "note": ""}
            for alias in m.get("aliases", []):
                akey = (source, alias)
                if akey not in self.mapping:
                    self.mapping[akey] = {"source": source, "source_name": alias, "model_id": mid,
                                          "status": "seed_alias", "note": f"listed under {name}"}
            self._fill(mid, m)

    def _fill(self, mid: str, m: dict):
        rec = self.models.get(mid)
        if not rec:
            return
        for k in ("lab", "release_date"):
            if not rec.get(k) and m.get(k):
                rec[k] = m[k]
        if rec.get("open_weights") is None and m.get("open_weights") is not None:
            rec["open_weights"] = m["open_weights"]

    def _index(self):
        idx = {}
        for mid, r in self.models.items():
            for n in (mid, r["name"]):
                idx.setdefault(norm_key(n), set()).add(mid)
        for (src, name), r in self.mapping.items():
            if r["status"] != "rejected":
                idx.setdefault(norm_key(name), set()).add(r["model_id"])
        return idx

    def _exact(self, name: str, aliases=()) -> str | None:
        idx = self._index()
        for n in (name, *aliases):
            hits = idx.get(norm_key(n), set())
            if len(hits) == 1:
                return next(iter(hits))
        return None

    # ---------- resolution ----------
    def resolve(self, source: str, names: list[str], meta: dict | None = None) -> Resolution:
        res = Resolution()
        meta = meta or {}
        idx = self._index()
        keys = list(idx)
        for name in dict.fromkeys(names):
            k = (source, name)
            row = self.mapping.get(k)
            if row and row["status"] == "rejected":
                row = None
            if row and row["model_id"] in self.models:
                res.matched[k] = row["model_id"]
                self._fill(row["model_id"], meta.get(name, {}))
                continue
            hits = set()
            for n in (name, *meta.get(name, {}).get("aliases", [])):
                hits |= idx.get(norm_key(n), set())
            if len(hits) == 1 and not (k in self.mapping and self.mapping[k]["status"] == "rejected"):
                mid = next(iter(hits))
                res.matched[k] = mid
                if k not in self.mapping:
                    self.mapping[k] = {"source": source, "source_name": name, "model_id": mid,
                                       "status": "auto_exact", "note": ""}
                    res.new_auto.append(self.mapping[k])
                self._fill(mid, meta.get(name, {}))
                continue
            sugg, seen = [], set()
            for s_ in difflib.get_close_matches(norm_key(name), keys, n=8, cutoff=0.75):
                for mid in sorted(idx[s_]):
                    if mid not in seen and len(sugg) < 3:
                        seen.add(mid)
                        sugg.append((mid, round(difflib.SequenceMatcher(None, norm_key(name), s_).ratio(), 2)))
            if len(hits) > 1:
                sugg = [(h, 1.0) for h in sorted(hits)]
            res.unmatched[k] = sugg
            vk = variant_key(name)
            vhits = {mid for mid, r in self.models.items() if variant_key(r["name"]) == vk or variant_key(mid) == vk}
            if len(vhits) == 1:
                res.variants[k] = next(iter(vhits))
        return res


def provisional_id(source: str, name: str) -> str:
    return f"{source}~{slugify(name)}"


def write_unmatched_report(results: dict[str, Resolution], counts: dict, path: Path = REPORTS / "unmatched.md",
                           best_tier: dict | None = None):
    """Markdown report plus reports/mapping_candidates.csv for review.

    Rows are ordered by the best tier the name reached in any feed, so the
    names that matter most on the page come first.
    """
    best_tier = best_tier or {}
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Unmatched model names", "",
             "Names below did not map to a canonical model. They are shown on the page as",
             "separate provisional entries and are never merged automatically. To merge one,",
             "add a row to `data/registry/mapping.csv` with status `reviewed`; to block a",
             "suggestion, add it with status `rejected`. `reports/mapping_candidates.csv`",
             "has the same rows in a form that can be edited and applied with",
             "`python -m pipeline.apply_mapping`.", "",
             "\"Variant of\" means the name equals a canonical model once effort or mode",
             "words (High, Thinking, Max, Preview...) and dates are removed. It is a hint,",
             "not a match.", "",
             "| Source | Names seen | Matched | Unmatched | Unmatched with a variant hint |", "|---|---:|---:|---:|---:|"]
    for src, res in results.items():
        lines.append(f"| {src} | {counts.get(src, 0)} | {len(res.matched)} | {len(res.unmatched)} | {len(res.variants)} |")
    cand = []
    for src, res in results.items():
        if not res.unmatched:
            continue
        rows = sorted(res.unmatched.items(), key=lambda kv: (best_tier.get(kv[0], 9), kv[0][1].lower()))
        lines += ["", f"## {src} ({len(res.unmatched)})", "",
                  "| Source name | Best tier on page | Variant of | Fuzzy suggestions (model_id, similarity) |", "|---|---:|---|---|"]
        for (s_, name), sugg in rows:
            bt = best_tier.get((s_, name))
            var = res.variants.get((s_, name))
            sg = ", ".join(f"`{m}` ({r})" for m, r in sugg) or "none"
            lines.append(f"| `{name}` | {bt or '-'} | {'`' + var + '`' if var else ''} | {sg} |")
            cand.append({"source": s_, "source_name": name, "best_tier": bt or "",
                         "suggested_model_id": var or (sugg[0][0] if sugg else ""),
                         "basis": "variant" if var else (f"fuzzy {sugg[0][1]}" if sugg else ""),
                         "accept": ""})
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with (path.parent / "mapping_candidates.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["source", "source_name", "best_tier", "suggested_model_id", "basis", "accept"])
        w.writeheader()
        w.writerows(cand)


def write_auto_report(results: dict[str, Resolution], path: Path = REPORTS / "auto_matches.md"):
    lines = ["# Automatic exact-name matches (this run)", "",
             "Added to `data/registry/mapping.csv` with status `auto_exact`. Change the",
             "status to `rejected` if any is wrong.", "", "| Source | Source name | model_id |", "|---|---|---|"]
    n = 0
    for src, res in results.items():
        for r in res.new_auto:
            lines.append(f"| {src} | `{r['source_name']}` | `{r['model_id']}` |")
            n += 1
    if n == 0:
        lines.append("| | none | |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
