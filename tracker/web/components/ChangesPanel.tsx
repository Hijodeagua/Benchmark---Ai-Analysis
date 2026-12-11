import type { Changes, Latest } from "./types";

export default function ChangesPanel({ changes, data }: { changes: Changes; data: Latest }) {
  const dname = (id: string) => data.domains.find((d) => d.id === id)?.name ?? id;
  const fname = (id: string) => data.feeds[id]?.label ?? id;
  const empty = Object.entries(changes.counts).every(([, v]) => v === 0);
  return (
    <section className="card changes" aria-labelledby="changes-h">
      <h2 id="changes-h" style={{ marginTop: 0 }}>What changed</h2>
      <p className="muted">
        {changes.previous_date ? `${changes.date} compared with ${changes.previous_date}.` : `${changes.date}: first snapshot, nothing to compare yet.`}
      </p>
      {empty && <p>No changes.</p>}
      {changes.new_models.length > 0 && (<><h3>New models ({changes.new_models.length})</h3><ul>
        {changes.new_models.slice(0, 15).map((m) => <li key={m.model_id}>{m.name}{m.lab ? ` (${m.lab})` : ""}: {m.domains.map(dname).join(", ")}</li>)}
        {changes.new_models.length > 15 && <li>and {changes.new_models.length - 15} more</li>}
      </ul></>)}
      {changes.tier_changes.length > 0 && (<><h3>Tier changes ({changes.tier_changes.length})</h3><ul>
        {changes.tier_changes.slice(0, 15).map((c) => <li key={c.domain + c.model_id}>{c.name}, {dname(c.domain)}: tier {c.from} to {c.to}</li>)}
        {changes.tier_changes.length > 15 && <li>and {changes.tier_changes.length - 15} more</li>}
      </ul></>)}
      {changes.price_changes.length > 0 && (<><h3>Price changes over 5% ({changes.price_changes.length})</h3><ul>
        {changes.price_changes.slice(0, 15).map((c) => <li key={c.model_id + c.source + c.field}>{c.name}, {c.field} price ({data.sources[c.source]?.name}): ${c.from} to ${c.to} per million tokens ({c.pct > 0 ? "+" : ""}{c.pct}%)</li>)}
      </ul></>)}
      {changes.new_leaders.length > 0 && (<><h3>New top point estimate ({changes.new_leaders.length})</h3><ul>
        {changes.new_leaders.map((c) => <li key={c.domain + c.feed}>{dname(c.domain)}, {fname(c.feed)}: {c.previous?.name ?? "none"} to {c.current?.name ?? "none"}</li>)}
      </ul><p className="muted">The highest single score; usually tied with others in tier 1.</p></>)}
      {changes.sources_failed.length > 0 && (<><h3>Sources not refreshed</h3><ul>
        {changes.sources_failed.map((s) => <li key={s.source}>{data.sources[s.source]?.name ?? s.source}: {s.status}{s.last_success ? `, using data from ${s.last_success}` : ", no data yet"}</li>)}
      </ul></>)}
    </section>
  );
}
