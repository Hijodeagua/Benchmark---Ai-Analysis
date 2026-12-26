import type { Latest, SpotCard } from "./types";

function Badge({ t, g }: { t?: number; g?: number }) {
  return t ? <><b>{g ?? ""}</b> <span className={`badge b${t}`}>{t}</span></> : <span className="muted">–</span>;
}

export default function NewestModel({ data }: { data: Latest }) {
  const recent = data.spotlight?.recent ?? [];
  if (!recent.length) return null;
  const [top, ...rest] = recent;
  const active = data.domains.filter((d) => d.status === "active" && d.feeds_with_data.length > 0);
  const tierOf = (c: { tiers: SpotCard["tiers"] }, d: string) => c.tiers.find((t) => t.domain === d)?.tier;
  const gradeOf = (c: { tiers: SpotCard["tiers"] }, d: string) => c.tiers.find((t) => t.domain === d)?.grade;

  return (
    <section className="card hero" aria-labelledby="newest-h">
      <p className="muted" style={{ margin: 0 }}>Newest model</p>
      <h2 id="newest-h" style={{ margin: "2px 0 4px" }}>{top.name}</h2>
      <p className="muted">{top.lab} · {top.release_date}</p>

      {top.tiers.length === 0 && <p>Not scored yet.{top.predecessor ? ` Shown next to ${top.predecessor.name}.` : ""}</p>}

      <div className="scroll">
        <table>
          <thead>
            <tr><th>Domain</th><th className="num">{top.name}</th>
              {top.predecessor && <th className="num">{top.predecessor.name}</th>}</tr>
          </thead>
          <tbody>
            {active.map((d) => (
              <tr key={d.id}>
                <td>{d.name}</td>
                <td className="num"><Badge t={tierOf(top, d.id)} g={gradeOf(top, d.id)} /></td>
                {top.predecessor && <td className="num"><Badge t={tierOf(top.predecessor, d.id)} g={gradeOf(top.predecessor, d.id)} /></td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {top.links.length > 0 && (
        <>
          <h3>Read more</h3>
          <ul className="links">
            {top.links.map((l) => (
              <li key={l.url}><a href={l.url} rel="noopener noreferrer">{l.title}</a>
                {l.publisher ? <span className="muted"> · {l.publisher}{l.date ? `, ${l.date}` : ""}</span> : null}</li>
            ))}
          </ul>
        </>
      )}

      {rest.length > 0 && (
        <>
          <h3>Also new</h3>
          <ul className="links">
            {rest.map((c) => (
              <li key={c.model_id}>
                {c.name} <span className="muted">({c.lab}, {c.release_date})</span>{" "}
                {c.tiers.length ? c.tiers.map((t) => (
                  <span key={t.domain} className="muted" style={{ whiteSpace: "nowrap" }}>
                    {data.domains.find((d) => d.id === t.domain)?.name} <Badge t={t.tier} g={t.grade} />{" "}
                  </span>
                )) : <span className="muted">not scored</span>}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
