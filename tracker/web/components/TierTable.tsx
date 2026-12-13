"use client";

import { Fragment, useState } from "react";
import type { Domain, Latest } from "./types";
import { fmtInterval, sourceDate, weightsLabel } from "./format";

const PAGE = 30;

export default function TierTable({ data, domain, keep }: { data: Latest; domain: Domain; keep: (mid: string) => boolean }) {
  const [limit, setLimit] = useState(PAGE);
  const feeds = domain.feeds_with_data;
  const rows = domain.entries.filter((e) => keep(e.model_id));
  const shown = rows.slice(0, limit);
  const banded = feeds.filter((f) => data.feeds[f].method === "bands");
  const score = (fid: string, mid: string) => data.feeds[fid].entries.find((e) => e.model_id === mid);

  return (
    <div className="card">
      <p className="muted">
        Each score shows a 90% interval (±). A model's tier is the average of its source tiers, rounded. Within a tier,
        models scored by more sources come first, then by average score. Tier counts as supported when a source puts the model in that tier.
        {(domain.stale_feeds ?? []).length > 0 && <> Not counted toward tiers because they have not scored recent models: {(domain.stale_feeds ?? []).map((f) => data.feeds[f].label).join(", ")}.</>}
        {(domain.weak_feeds ?? []).length > 0 && <> Not counted toward tiers because most models tie in tier 1 there: {(domain.weak_feeds ?? []).map((f) => data.feeds[f].label).join(", ")}.</>}
        {banded.length > 0 && <> Sources marked “no uncertainty available” are tiered by score bands instead.</>}
      </p>
      <div className="scroll">
        <table className="tiertable">
          <thead>
            <tr>
              <th>Model</th>
              <th>Lab</th>
              <th>Weights</th>
              {feeds.map((f) => (
                <th key={f} className="num">
                  {data.feeds[f].label}
                  {data.feeds[f].method === "bands" ? " (no uncertainty available)" : ""}
                  {(domain.stale_feeds ?? []).includes(f) ? " (not counted: no recent models)" : ""}
                  {(domain.weak_feeds ?? []).includes(f) ? " (not counted: most models tie)" : ""}
                  <br /><span className="muted">{data.sources[data.feeds[f].source].name}, {sourceDate(data, f)}</span>
                </th>
              ))}
              <th className="num">Sources agreeing</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((e, i) => {
              const m = data.models[e.model_id];
              const newTier = i === 0 || shown[i - 1].tier !== e.tier;
              return (
                <Fragment key={e.model_id}>
                  {newTier && (
                    <tr className="tierhead">
                      <td colSpan={4 + feeds.length}>
                        <span className={`badge b${e.tier}`}>{e.tier}</span>{" "}
                        Tier {e.tier}{e.tier === 4 ? " and below" : ""}
                      </td>
                    </tr>
                  )}
                  <tr>
                    <td>{m.name}{m.provisional ? " *" : ""}</td>
                    <td>{m.lab || "–"}</td>
                    <td>{weightsLabel(m.open_weights)}</td>
                    {feeds.map((f) => {
                      const s = score(f, e.model_id);
                      return (
                        <td key={f} className="num">
                          {s ? <>{fmtInterval(data.feeds[f], s.score, s.se)} <span className={`badge b${s.tier}`}>{s.tier}</span></> : "–"}
                        </td>
                      );
                    })}
                    <td className="num">{e.support.agree} of {e.support.total}</td>
                  </tr>
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <p className="muted">No models match these filters.</p>}
      {rows.length > limit && (
        <div className="more"><button onClick={() => setLimit(limit + 100)}>Show more ({rows.length - limit} left)</button></div>
      )}
      <p className="muted">* Name not yet matched to the model registry; shown as reported by its source.</p>
    </div>
  );
}
