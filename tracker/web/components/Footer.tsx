import type { Latest } from "./types";

export default function Footer({ data }: { data: Latest }) {
  return (
    <footer>
      <p>Data date {data.data_date}. Refreshed nightly. Tiers and numbers only; no source or model is described as best.</p>
      <p>Sources:</p>
      <ul>
        {Object.entries(data.sources).map(([id, s]) => (
          <li key={id}>
            <a href={s.url} rel="noopener noreferrer">{s.name}</a>: {s.attribution}.{" "}
            {s.status === "ok" ? `Retrieved ${s.retrieved_at?.slice(0, 10)}.`
              : s.status === "skipped" ? "Not included in this build."
              : s.last_success ? `Not refreshed today; data from ${s.last_success}.` : "Not available."}
          </li>
        ))}
      </ul>
      <p>Built by Tremayne Watterson.</p>
    </footer>
  );
}
