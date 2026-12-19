# Two-day dry run

Result: PASS. changes.json for day 2 lists exactly the planted differences.

Expected:

```json
{
 "new_models": [
  "arena~nova-2"
 ],
 "tier_changes": [
  [
   "coding",
   "beta-one",
   2,
   1
  ]
 ],
 "price_changes": [
  [
   "alpha-one",
   "aa",
   "blended"
  ],
  [
   "alpha-one",
   "aa",
   "input"
  ],
  [
   "alpha-one",
   "aa",
   "output"
  ]
 ],
 "new_leaders": [
  [
   "writing",
   "arena:text_style_control:creative_writing",
   "alpha-one",
   "gamma-one"
  ]
 ],
 "sources_failed": [
  "openrouter"
 ]
}
```

Got:

```json
{
 "new_models": [
  "arena~nova-2"
 ],
 "tier_changes": [
  [
   "coding",
   "beta-one",
   2,
   1
  ]
 ],
 "price_changes": [
  [
   "alpha-one",
   "aa",
   "blended"
  ],
  [
   "alpha-one",
   "aa",
   "input"
  ],
  [
   "alpha-one",
   "aa",
   "output"
  ]
 ],
 "new_leaders": [
  [
   "writing",
   "arena:text_style_control:creative_writing",
   "alpha-one",
   "gamma-one"
  ]
 ],
 "sources_failed": [
  "openrouter"
 ]
}
```
