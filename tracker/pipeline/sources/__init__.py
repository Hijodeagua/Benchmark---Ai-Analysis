"""Source adapters. Each exposes fetch() -> normalized payload dict.

Payload shape (all keys optional except source/retrieved_at/sha256):
  source, retrieved_at, sha256, data_as_of,
  feeds:   {feed_id: [ {name, score, se, lab, open_weights, n} ]}
  meta:    [ {name, lab, release_date, open_weights, family, aliases} ]
  history: {feed_id: [ {date, name, score, lab, open_weights} ]}
  prices:  [ {name, input, output, blended, tps} ]
  notes:   [str]
"""


class SchemaChanged(Exception):
    """Upstream columns or fields no longer match what the adapter expects."""


class SourceUnavailable(Exception):
    """Network error, auth error, or a missing key. Not a schema problem."""


class SourceSkipped(Exception):
    """Source intentionally skipped (e.g. no API key)."""
