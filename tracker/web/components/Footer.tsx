import type { Latest } from "./types";

export default function Footer({ data }: { data: Latest }) {
  return (
    <footer>
      <p>Updated nightly · {data.data_date}</p>
      <ul>
        {Object.entries(data.sources).filter(([, s]) => s.status !== "skipped").map(([id, s]) => (
          <li key={id}>
            <a href={s.url} rel="noopener noreferrer">{s.name}</a> · {s.attribution}
          </li>
        ))}
      </ul>
      <p>Built by Tremayne Watterson.</p>
    </footer>
  );
}
