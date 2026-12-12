import type { Latest, SpotCard } from "./types";
import { weightsLabel } from "./format";

function Badge({ t }: { t?: number }) {
  return t ? <span className={`badge b${t}`}>{t}</span> : <span className="muted">–</span>;
}

export default function NewestModel({ data }: { data: Latest }) {
  const recent = data.spotlight?.recent ?? [];
  if (!recent.length) return null;
  const [top, ...rest] = recent;
  const active = data.domains.filter((d) => d.status === "active" && d.feeds_with_data.length > 0);
  const tierOf = (c: { tiers: SpotCard["tiers"] }, d: string) => c.tiers.find((t) => t.domain === d)?.tier;

  return (
    <section className="card hero" aria-labelledby="newest-h">
      <p className="muted" style={{ margin: 0 }}>Newest model</p>
      <h2 id="newest-h" style={{ margin: "2px 0 4px" }}>{top.name}</h2>
      <p className="muted">{top.lab} · released {top.release_date} · {weightsLabel(top.open_weights)} weights</p>

      {top.tiers.length === 0 ? (
        <p>No source has published scores for it yet, so it has no tier. It appears here once Arena, Epoch AI or
          OpenRouter post results{top.predecessor ? `; until then, here is where ${top.predecessor.name} stands` : ""}.</p>
      ) : (
        <p>Scored so far in {top.tiers.length} domain{top.tiers.length > 1 ? "s" : ""}.</p>
      )}

      <div className="scroll">
        <table>
          <thead>
            <tr><th>Domain</th><th className="num">{top.name}</th>
              {top.predecessor && <th className="num">{top.predecessor.name} ({top.predecessor.release_date.slice(0, 7)})</th>}</tr>
          </thead>
          <tbody>
            {active.map((d) => (
              <tr key={d.id}>
                <td>{d.name}</td>
                <td className="num"><Badge t={tierOf(top, d.id)} /></td>
                {top.predecessor && <td className="num"><Badge t={tierOf(top.predecessor, d.id)} /></td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted">Tier 1 = cannot be told apart from the top score at 90%. Tier 4 includes everything below tier 3. “–” = not scored in that domain.</p>

      {top.links.length > 0 && (
        <>
          <h3>Coverage</h3>
          <ul className="links">
            {top.links.map((l) => (
              <li key={l.url}><a href={l.url} rel="noopener noreferrer">{l.title}</a>
                {l.publisher ? <span className="muted"> · {l.publisher}{l.date ? `, ${l.date}` : ""}</span> : null}</li>
            ))}
          </ul>
          <p className="muted">Hand-picked links to outside articles; their claims are not checked here.</p>
        </>
      )}

      {rest.length > 0 && (
        <>
          <h3>Other recent releases</h3>
          <ul className="links">
            {rest.map((c) => (
              <li key={c.model_id}>
                {c.name} <span className="muted">({c.lab}, {c.release_date})</span>{" "}
                {c.tiers.length ? c.tiers.map((t) => (
                  <span key={t.domain} className="muted" style={{ whiteSpace: "nowrap" }}>
                    {data.domains.find((d) => d.id === t.domain)?.name} <Badge t={t.tier} />{" "}
                  </span>
                )) : <span className="muted">not scored yet</span>}
              </li>
            ))}
          </ul>
        </>
      )}
      <p className="muted">Release dates: Epoch AI model metadata, {data.data_date}.</p>
    </section>
  );
}
