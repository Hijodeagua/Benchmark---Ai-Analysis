"""Name handling: turn source model names into launch ids."""
import csv
import re

from study.config import MID_WORDS, SMALL_WORDS, TRACKER_REGISTRY

_PAREN = re.compile(r"\([^)]*\)")
_DATE = re.compile(r"[-_ ](20\d{6}|\d{4}-\d{2}-\d{2}|\d{4})$")
_TAIL = re.compile(r"[-_ ](preview(?:[-_ ]\d\d[-_ ]\d\d)?|experimental|exp(?:[-_ ]\d+)?|latest|beta(?: \d+)?|"
                   r"thinking(?:[-_ ]\d+k)?|\d+k|it|instruct|high|low|medium|max|xhigh|minimal|00\d)$", re.I)
_MID_DATE = re.compile(r"[-_ ]20\d{6}(?=[-_ ]|$)")
_PROPRIETARY = {"proprietary", "closed", "", "none", "nan"}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def base_name(name: str) -> str:
    """Drop effort/variant notes, date stamps and preview tags: 'X (High, 20250929)' -> 'X'."""
    s = _MID_DATE.sub("", _PAREN.sub(" ", str(name))).strip()
    for _ in range(5):
        new = _TAIL.sub("", _DATE.sub("", s).strip()).strip()
        if new == s:
            break
        s = new
    return re.sub(r"\s+", " ", s)


def is_open(license_value) -> bool:
    return str(license_value).strip().lower() not in _PROPRIETARY if license_value is not None else False


def model_class(name: str) -> str:
    s = slug(name)
    tokens = set(s.split("-"))
    for w in SMALL_WORDS:
        if w in tokens or ("-" in w and w in s):
            return "small"
    for w in MID_WORDS:
        if w in tokens:
            return "mid"
    return "flagship"


class Registry:
    """Read-only view of the tracker's model registry (release dates, labs, name mapping)."""

    def __init__(self, models: list[dict] | None = None, mapping: list[dict] | None = None):
        if models is None:
            models = _read(TRACKER_REGISTRY / "models.csv")
        if mapping is None:
            mapping = _read(TRACKER_REGISTRY / "mapping.csv")
        self.models = {m["model_id"]: m for m in models}
        self._by_slug = {}
        for m in models:
            self._by_slug.setdefault(slug(m["name"]), m["model_id"])
            self._by_slug.setdefault(m["model_id"], m["model_id"])
        self._map = {(r["source"], r["source_name"]): r["model_id"] for r in mapping if r.get("model_id")}

    def launch_id(self, source: str, name: str) -> tuple[str, bool]:
        """Return (launch_id, matched_in_registry)."""
        hit = self._map.get((source, name))
        if hit in self.models:
            return hit, True
        s = slug(base_name(name))
        if s in self._by_slug:
            return self._by_slug[s], True
        return s, False

    def release_date(self, launch_id: str) -> str | None:
        d = (self.models.get(launch_id) or {}).get("release_date") or ""
        return d[:10] if re.match(r"\d{4}-\d{2}-\d{2}", d) else None

    def display(self, launch_id: str) -> str | None:
        return (self.models.get(launch_id) or {}).get("name")


def _read(path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
