# changes.json schema (v1.0)

Written every run to `public/data/changes.json`. It compares today's snapshot with the most recent earlier file in `data/snapshots/`. Machine-checked by `pipeline/schemas/changes.schema.json`. Fields are never renamed within a major version; new optional fields bump the minor version.

```json
{
  "schema_version": "1.0",
  "date": "2026-12-12",
  "previous_date": "2026-12-11",
  "generated_at": "2026-12-12T06:20:03Z",
  "new_models":    [{"model_id": "x", "name": "X", "lab": "Lab", "domains": ["coding"]}],
  "tier_changes":  [{"domain": "coding", "model_id": "x", "name": "X", "from": 2, "to": 1}],
  "price_changes": [{"model_id": "x", "name": "X", "source": "aa", "field": "blended", "from": 10.0, "to": 8.0, "pct": -20.0}],
  "new_leaders":   [{"domain": "writing", "feed": "arena:text_style_control:creative_writing",
                     "previous": {"model_id": "a", "name": "A"}, "current": {"model_id": "b", "name": "B"}}],
  "sources_failed":[{"source": "aa", "status": "skipped", "message": "AA_API_KEY not set ...", "last_success": null}],
  "counts": {"new_models": 1, "tier_changes": 1, "price_changes": 1, "new_leaders": 1, "sources_failed": 1}
}
```

| Field | Meaning |
|---|---|
| `date`, `previous_date` | Snapshot dates compared. `previous_date` is null on the first run; then every list except `sources_failed` is empty. |
| `new_models` | Models in any domain today that were in no domain in the previous snapshot. A `model_id` containing `~` is provisional (an unmatched name). |
| `tier_changes` | Domain-level tier moved for a model present in that domain on both days. Tiers run 1 to 4; 1 is the top group. |
| `price_changes` | Input, output or blended (3:1) price per million tokens moved more than 5% either way. `source` is `aa` or `openrouter`. `pct` is the percent change, one decimal. |
| `new_leaders` | The top point estimate of a feed within a domain changed. This is the highest score, not a claim that the model is best: it is usually tied with others in tier 1. |
| `sources_failed` | Sources not refreshed today. `status`: `failed` (network or HTTP error), `skipped` (no API key), `schema_changed` (upstream format changed; the nightly job fails and opens an issue). `last_success` is the date of the cached data still in use, or null. |
| `counts` | Length of each list, for quick checks. |

Lists are sorted by domain then model_id, so the file is stable for diffing.
