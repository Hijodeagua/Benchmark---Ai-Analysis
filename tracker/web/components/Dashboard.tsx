"use client";

import { useEffect, useMemo, useState } from "react";
import type { Changes, Latest } from "./types";
import TierTable from "./TierTable";
import ChangesPanel from "./ChangesPanel";
import NewestModel from "./NewestModel";
import { PriceScatter, DateScatter, HistoryLines } from "./Charts";
import Footer from "./Footer";

const BASE = process.env.NEXT_PUBLIC_BASE_PATH || "";

export default function Dashboard() {
  const [data, setData] = useState<Latest | null>(null);
  const [changes, setChanges] = useState<Changes | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [domainId, setDomainId] = useState("coding");
  const [lab, setLab] = useState("all");
  const [weights, setWeights] = useState("all");
  const [feedId, setFeedId] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetch(`${BASE}/data/latest.json`).then((r) => r.json()),
      fetch(`${BASE}/data/changes.json`).then((r) => r.json()),
    ])
      .then(([l, c]) => { setData(l); setChanges(c); })
      .catch((e) => setError(String(e)));
  }, []);

  const domain = data?.domains.find((d) => d.id === domainId);
  const chartFeeds = useMemo(() => domain?.feeds_with_data ?? [], [domain]);
  const activeFeed = feedId && chartFeeds.includes(feedId) ? feedId : chartFeeds[0] ?? null;

  const labs = useMemo(() => {
    if (!data || !domain) return [];
    const s = new Set(domain.entries.map((e) => data.models[e.model_id]?.lab).filter(Boolean) as string[]);
    return [...s].sort((a, b) => a.localeCompare(b));
  }, [data, domain]);

  if (error) return <main><p>Could not load data: {error}</p></main>;
  if (!data || !changes || !domain) return <main><p className="muted">Loading…</p></main>;

  const keep = (mid: string) => {
    const m = data.models[mid];
    if (!m) return false;
    if (lab !== "all" && m.lab !== lab) return false;
    if (weights === "open" && m.open_weights !== true) return false;
    if (weights === "closed" && m.open_weights !== false) return false;
    return true;
  };

  return (
    <main>
      <h1>AI model tracker</h1>
      <p className="muted">
        Which models sit in the top tier for each use, from public leaderboards. Tier 1 is every model that cannot be
        told apart from the top score at 90% confidence; there is no single ranking and no overall score.
        Data date {data.data_date}.
      </p>

      <NewestModel data={data} />

      <ChangesPanel changes={changes} data={data} />

      <h2>Tiers by domain</h2>
      <div className="tabs" role="group" aria-label="Domain">
        {data.domains.map((d) => (
          <button key={d.id} aria-pressed={d.id === domainId} disabled={d.status === "placeholder"}
            title={d.status === "placeholder" ? "Coming in version 2" : undefined}
            onClick={() => { setDomainId(d.id); setFeedId(null); setLab("all"); }}>
            {d.name}{d.status === "placeholder" ? " (v2)" : ""}
          </button>
        ))}
      </div>

      <div className="controls">
        <label>Lab
          <select value={lab} onChange={(e) => setLab(e.target.value)}>
            <option value="all">All labs</option>
            {labs.map((l) => <option key={l} value={l}>{l}</option>)}
          </select>
        </label>
        <label>Weights
          <select value={weights} onChange={(e) => setWeights(e.target.value)}>
            <option value="all">Open and closed</option>
            <option value="open">Open weights</option>
            <option value="closed">Closed weights</option>
          </select>
        </label>
      </div>

      {domain.feeds_with_data.length === 0 ? (
        <p className="card">No source for this domain has data yet. {domain.id === "cost_speed"
          ? "Cost and speed need the Artificial Analysis key (see footer)." : ""}</p>
      ) : (
        <TierTable data={data} domain={domain} keep={keep} />
      )}

      {chartFeeds.length > 0 && activeFeed && (
        <>
          <h2>Charts for {domain.name}</h2>
          {chartFeeds.length > 1 && (
            <div className="controls">
              <label>Score shown in charts
                <select value={activeFeed} onChange={(e) => setFeedId(e.target.value)}>
                  {chartFeeds.map((f) => <option key={f} value={f}>{data.feeds[f].label}</option>)}
                </select>
              </label>
            </div>
          )}
          <PriceScatter data={data} feedId={activeFeed} keep={keep} />
          <DateScatter data={data} feedId={activeFeed} keep={keep} />
          <HistoryLines data={data} domain={domain} />
        </>
      )}

      <Footer data={data} />
    </main>
  );
}
