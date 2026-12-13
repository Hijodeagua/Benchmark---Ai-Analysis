"use client";

import { useEffect, useMemo, useState } from "react";
import type { Changes, Latest } from "./types";
import TierTable from "./TierTable";
import ChangesPanel from "./ChangesPanel";
import NewestModel from "./NewestModel";
import { PriceScatter, DateScatter, HistoryLines, SERIES } from "./Charts";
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
  const [since, setSince] = useState("all");
  const [highlight, setHighlight] = useState<string[]>(["Anthropic", "OpenAI", "Google DeepMind"]);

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

  const chipLabs = useMemo(() => {
    if (!data || !domain) return [] as string[];
    const seen: string[] = [];
    for (const e of domain.entries) {
      const l = data.models[e.model_id]?.lab;
      if (l && !seen.includes(l)) seen.push(l);
      if (seen.length >= 8) break;
    }
    for (const l of ["Alibaba (Qwen)", "Moonshot AI"]) if (!seen.includes(l) && labs.includes(l)) seen.push(l);
    return seen;
  }, [data, domain, labs]);

  if (error) return <main><p>Could not load data: {error}</p></main>;
  if (!data || !changes || !domain) return <main><p className="muted">Loading…</p></main>;

  const keep = (mid: string) => {
    const m = data.models[mid];
    if (!m) return false;
    if (lab !== "all" && m.lab !== lab) return false;
    if (weights === "open" && m.open_weights !== true) return false;
    if (weights === "closed" && m.open_weights !== false) return false;
    if (since !== "all") {
      const cut = new Date(data.data_date);
      cut.setMonth(cut.getMonth() - Number(since));
      if (!m.release_date || m.release_date < cut.toISOString().slice(0, 10)) return false;
    }
    return true;
  };

  return (
    <main>
      <h1>AI model tracker</h1>
      <p className="muted">Tier 1 = statistically tied for the top score. Public leaderboards, updated nightly.</p>

      <NewestModel data={data} />

      <ChangesPanel changes={changes} data={data} />

      <h2>Tiers</h2>
      <div className="tabs" role="group" aria-label="Domain">
        {data.domains.filter((d) => d.status !== "placeholder" && d.feeds_with_data.length > 0).map((d) => (
          <button key={d.id} aria-pressed={d.id === domainId} disabled={d.status === "placeholder"}
            title={d.status === "placeholder" ? "Coming in version 2" : undefined}
            onClick={() => { setDomainId(d.id); setFeedId(null); setLab("all"); }}>
            {d.name}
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
        <label>Released
          <select value={since} onChange={(e) => setSince(e.target.value)}>
            <option value="all">Any time</option>
            <option value="3">Last 3 months</option>
            <option value="6">Last 6 months</option>
            <option value="12">Last 12 months</option>
          </select>
        </label>
      </div>

      {domain.feeds_with_data.length === 0 ? (
        <p className="card muted">No data yet.</p>
      ) : (
        <TierTable data={data} domain={domain} keep={keep} />
      )}

      {chartFeeds.length > 0 && activeFeed && (
        <>
          <h2>Charts</h2>
          {chartFeeds.length > 1 && (
            <div className="controls">
              <label>Score
                <select value={activeFeed} onChange={(e) => setFeedId(e.target.value)}>
                  {chartFeeds.map((f) => <option key={f} value={f}>{data.feeds[f].label}</option>)}
                </select>
              </label>
            </div>
          )}
          <div className="chips" role="group" aria-label="Labs to color (up to 3)">
            <span className="muted">Color:</span>
            {chipLabs.map((l) => (
              <button key={l} aria-pressed={highlight.includes(l)} onClick={() => setHighlight((h) =>
                h.includes(l) ? h.filter((x) => x !== l) : [...h, l].slice(-3))}>
                {highlight.includes(l) && <span className="dot" style={{ background: SERIES[highlight.indexOf(l)] }} />}{l}
              </button>
            ))}
          </div>
          <PriceScatter data={data} feedId={activeFeed} keep={keep} highlight={highlight} />
          <DateScatter data={data} feedId={activeFeed} keep={keep} highlight={highlight} />
          <HistoryLines data={data} domain={domain} highlight={highlight} />
        </>
      )}

      <Footer data={data} />
    </main>
  );
}
