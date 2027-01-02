import hashlib
from datetime import datetime, timezone

import requests

from pipeline.config import HTTP_TIMEOUT, USER_AGENT
from pipeline.sources import SourceUnavailable


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class Fetcher:
    """Small wrapper that records a running sha256 over every byte fetched."""

    def __init__(self):
        self._h = hashlib.sha256()
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def get(self, url: str, headers: dict | None = None, params: dict | None = None) -> bytes:
        try:
            r = self.session.get(url, headers=headers or {}, params=params, timeout=HTTP_TIMEOUT)
        except requests.RequestException as e:  # network problems are not schema problems
            raise SourceUnavailable(f"{url}: {e}") from e
        if r.status_code != 200:
            raise SourceUnavailable(f"{url}: HTTP {r.status_code}")
        self._h.update(r.content)
        return r.content

    @property
    def sha256(self) -> str:
        return self._h.hexdigest()
