"use client";

import { Fragment, useState } from "react";
import type { Domain, Latest } from "./types";
import { fmtInterval, sourceDate } from "./format";

const PAGE = 25;

export default function TierTable({ data, domain, keep }: { data: Latest; domain: Domain; keep: (mid: string) => boolean }) {
  const [limit, setLimit] = useState(PAGE);
  const fid = domain.headline ?? domain.feeds_with_data[0];
  const feed = data.feeds[fid];
  const rows = domain.entries.filter((e) => keep(e.model_id));
  const shown = rows.slice(0, limit);
  const score = (mid: string) => feed.entries.find((e) => e.model_id === mid);

  return (
    <div className="card">
      <p className="muted">Grade: 100 = top score, lower = further behind. {data.sources[feed.source].name} · {feed.label} · {sourceDate(data, fid)}</p>
      <div className="scroll">
        <table className="tiertable">
          <thead>
            <tr><th>Model</th><th>Lab</th><th className="num">Grade</th><th className="num">Score</th></tr>
          </thead>
          <tbody>
            {shown.map((e, i) => {
              const m = data.models[e.model_id];
              const s = score(e.model_id);
              const newTier = i === 0 || shown[i - 1].tier !== e.tier;
              return (
                <Fragment key={e.model_id}>
                  {newTier && (
                    <tr className="tierhead">
                      <td colSpan={4}><span className={`badge b${e.tier}`}>{e.tier}</span> Tier {e.tier}</td>
                    </tr>
                  )}
                  <tr>
                    <td>{m.name}</td>
                    <td>{m.lab || "–"}</td>
                    <td className="num"><b>{e.grade ?? "–"}</b></td>
                    <td className="num muted">{s ? fmtInterval(feed, s.score, s.se) : "–"}</td>
                  </tr>
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <p className="muted">No models match.</p>}
      {rows.length > limit && (
        <div className="more"><button onClick={() => setLimit(limit + 100)}>Show more</button></div>
      )}
    </div>
  );
}
