import type { Changes, Latest } from "./types";

export default function ChangesPanel({ changes, data }: { changes: Changes; data: Latest }) {
  const dname = (id: string) => data.domains.find((d) => d.id === id)?.name ?? id;
  const fname = (id: string) => data.feeds[id]?.label ?? id;
  const empty = Object.entries(changes.counts).every(([, v]) => v === 0);
  return (
    <section className="card changes" aria-labelledby="changes-h">
      <h2 id="changes-h" style={{ marginTop: 0 }}>Since yesterday</h2>
      {empty && <p>No changes.</p>}
      {changes.new_models.length > 0 && (<><h3>New models ({changes.new_models.length})</h3><ul>
        {changes.new_models.slice(0, 5).map((m) => <li key={m.model_id}>{m.name}{m.lab ? ` (${m.lab})` : ""}: {m.domains.map(dname).join(", ")}</li>)}
        {changes.new_models.length > 5 && <li>and {changes.new_models.length - 5} more</li>}
      </ul></>)}
      {changes.tier_changes.length > 0 && (<><h3>Tier changes ({changes.tier_changes.length})</h3><ul>
        {changes.tier_changes.slice(0, 5).map((c) => <li key={c.domain + c.model_id}>{c.name}, {dname(c.domain)}: tier {c.from} to {c.to}</li>)}
        {changes.tier_changes.length > 5 && <li>and {changes.tier_changes.length - 5} more</li>}
      </ul></>)}
      {changes.price_changes.length > 0 && (<><h3>Price changes ({changes.price_changes.length})</h3><ul>
        {changes.price_changes.slice(0, 5).map((c) => <li key={c.model_id + c.source + c.field}>{c.name}: {c.pct > 0 ? "+" : ""}{c.pct}%</li>)}
      </ul></>)}
      {changes.new_leaders.length > 0 && (<><h3>New #1 score ({changes.new_leaders.length})</h3><ul>
        {changes.new_leaders.map((c) => <li key={c.domain + c.feed}>{dname(c.domain)}, {fname(c.feed)}: {c.previous?.name ?? "none"} to {c.current?.name ?? "none"}</li>)}
      </ul></>)}
      {changes.sources_failed.length > 0 && (<><h3>Not refreshed</h3><ul>
        {changes.sources_failed.map((s) => <li key={s.source}>{data.sources[s.source]?.name ?? s.source}</li>)}
      </ul></>)}
    </section>
  );
}
