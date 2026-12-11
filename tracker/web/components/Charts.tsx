"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";
import type { Domain, Latest } from "./types";
import { fmtScore, priceOf, sourceDate, sourceName } from "./format";

// Validated categorical palette (dataviz reference instance). Scatter uses at most
// three hues plus grey "Other" so every pair stays distinguishable.
const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const OTHER = "#9a9a9a";
const AXIS = { fontSize: 11, fill: "currentColor" };

type Pt = { x: number; y: number; name: string; lab: string };

function topGroups(points: Pt[], n: number): string[] {
  const best: Record<string, number> = {};
  for (const p of points) best[p.lab] = Math.max(best[p.lab] ?? -Infinity, p.y);
  return Object.keys(best).sort((a, b) => best[b] - best[a]).slice(0, n);
}

function byGroup(points: Pt[], groups: string[]) {
  const out: { name: string; color: string; pts: Pt[] }[] = groups.map((g, i) => ({
    name: g, color: SERIES[i], pts: points.filter((p) => p.lab === g),
  }));
  const rest = points.filter((p) => !groups.includes(p.lab));
  if (rest.length) out.push({ name: "Other labs", color: OTHER, pts: rest });
  return out;
}

function Caption({ data, feedId, extra }: { data: Latest; feedId: string; extra?: string }) {
  return (
    <p className="muted">
      Source: {sourceName(data, feedId)}, retrieved {sourceDate(data, feedId)}{extra ? `; ${extra}` : ""}.
    </p>
  );
}

function ScatterTip({ active, payload, fmtX, fmtY }: {
  active?: boolean; payload?: { payload: Pt }[]; fmtX: (v: number) => string; fmtY: (v: number) => string;
}) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="card" style={{ padding: 8, margin: 0, fontSize: 12 }}>
      <strong>{p.name}</strong><br />{p.lab}<br />{fmtY(p.y)} · {fmtX(p.x)}
    </div>
  );
}

function ScatterBlock({ title, points, xLabel, yLabel, fmtX, fmtY, xScale, xDomain, xTicks, caption }: {
  title: string; points: Pt[]; xLabel: string; yLabel: string; fmtX: (v: number) => string;
  fmtY: (v: number) => string; xScale: "log" | "time"; xDomain: [number, number]; xTicks?: number[];
  caption: React.ReactNode;
}) {
  const groups = byGroup(points, topGroups(points, 3));
  return (
    <section className="card">
      <h3 style={{ marginTop: 0 }}>{title}</h3>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 8, right: 12, bottom: 28, left: 4 }}>
            <CartesianGrid stroke="var(--line)" />
            <XAxis type="number" dataKey="x" scale={xScale === "log" ? "log" : "time"} domain={xDomain}
              ticks={xTicks} tickFormatter={fmtX} tick={AXIS}
              label={{ value: xLabel, position: "insideBottom", offset: -16, fontSize: 12, fill: "currentColor" }} />
            <YAxis type="number" dataKey="y" domain={["auto", "auto"]} tickFormatter={fmtY} tick={AXIS} width={52}
              label={{ value: yLabel, angle: -90, position: "insideLeft", fontSize: 12, fill: "currentColor", style: { textAnchor: "middle" } }} />
            <Tooltip content={<ScatterTip fmtX={fmtX} fmtY={fmtY} />} />
            <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} />
            {groups.map((g) => (
              <Scatter key={g.name} name={g.name} data={g.pts} fill={g.color} stroke="var(--bg)" strokeWidth={1}
                isAnimationActive={false} />
            ))}
          </ScatterChart>
        </ResponsiveContainer>
      </div>
      {caption}
    </section>
  );
}

export function PriceScatter({ data, feedId, keep }: { data: Latest; feedId: string; keep: (m: string) => boolean }) {
  const feed = data.feeds[feedId];
  const points: Pt[] = feed.entries.flatMap((e) => {
    const price = priceOf(data, e.model_id);
    const m = data.models[e.model_id];
    return price && price > 0 && keep(e.model_id) ? [{ x: price, y: e.score, name: m.name, lab: m.lab || "Unknown" }] : [];
  });
  if (points.length < 2) {
    return (
      <section className="card">
        <h3 style={{ marginTop: 0 }}>Score against price</h3>
        <p className="muted">No price data for these models yet. Prices come from Artificial Analysis, which is
          added once its free API key is configured.</p>
      </section>
    );
  }
  const xs = points.map((p) => p.x);
  const lo = Math.pow(10, Math.floor(Math.log10(Math.min(...xs))));
  const hi = Math.pow(10, Math.ceil(Math.log10(Math.max(...xs))));
  const ticks: number[] = [];
  for (let t = lo; t <= hi; t *= 10) ticks.push(t);
  const priceSrc = data.sources.aa?.status === "ok" || data.sources.aa?.last_success ? "aa" : "openrouter";
  return (
    <ScatterBlock title="Score against price" points={points}
      xLabel="Price, US dollars per million tokens (log scale)" yLabel={feed.metric}
      fmtX={(v) => `$${v < 1 ? v.toFixed(2) : v.toFixed(0)}`} fmtY={(v) => fmtScore(feed, v)}
      xScale="log" xDomain={[lo, hi]} xTicks={ticks}
      caption={<Caption data={data} feedId={feedId}
        extra={`price: ${data.sources[priceSrc].name}, blended 3:1 input to output, retrieved ${data.sources[priceSrc].retrieved_at?.slice(0, 10) ?? "n/a"}`} />} />
  );
}

export function DateScatter({ data, feedId, keep }: { data: Latest; feedId: string; keep: (m: string) => boolean }) {
  const feed = data.feeds[feedId];
  const points: Pt[] = feed.entries.flatMap((e) => {
    const m = data.models[e.model_id];
    const t = m?.release_date ? Date.parse(m.release_date) : NaN;
    return Number.isFinite(t) && keep(e.model_id) ? [{ x: t, y: e.score, name: m.name, lab: m.lab || "Unknown" }] : [];
  });
  const missing = feed.entries.filter((e) => keep(e.model_id)).length - points.length;
  if (points.length < 2) {
    return <section className="card"><h3 style={{ marginTop: 0 }}>Score against release date</h3>
      <p className="muted">Not enough models with a known release date.</p></section>;
  }
  const xs = points.map((p) => p.x);
  const fmtDate = (v: number) => new Date(v).toISOString().slice(0, 7);
  return (
    <ScatterBlock title="Score against release date" points={points}
      xLabel="Release date" yLabel={feed.metric} fmtX={fmtDate} fmtY={(v) => fmtScore(feed, v)}
      xScale="time" xDomain={[Math.min(...xs), Math.max(...xs)]}
      caption={<Caption data={data} feedId={feedId}
        extra={`release dates: model registry (Epoch AI metadata)${missing > 0 ? `; ${missing} models without a known date not shown` : ""}`} />} />
  );
}

export function HistoryLines({ data, domain }: { data: Latest; domain: Domain }) {
  const feeds = domain.feeds_with_data.filter((f) => data.history[f]);
  const [mode, setMode] = useState<"by_lab" | "by_weights">("by_lab");
  const [feedId, setFeedId] = useState<string | null>(null);
  const fid = feedId && feeds.includes(feedId) ? feedId : feeds[0];

  const { rows, groups } = useMemo(() => {
    if (!fid) return { rows: [], groups: [] as string[] };
    const h = data.history[fid][mode];
    const last = h.length ? h[h.length - 1].date : "";
    const latestBest: Record<string, number> = {};
    for (const r of h) if (r.date === last) latestBest[r.group] = r.best;
    const groups = mode === "by_weights" ? ["closed", "open"].filter((g) => h.some((r) => r.group === g))
      : Object.keys(latestBest).sort((a, b) => latestBest[b] - latestBest[a]).slice(0, 5);
    const byDate: Record<string, Record<string, number | string>> = {};
    for (const r of h) {
      if (!groups.includes(r.group)) continue;
      (byDate[r.date] ??= { date: r.date })[r.group] = r.best;
    }
    return { rows: Object.values(byDate).sort((a, b) => String(a.date).localeCompare(String(b.date))), groups };
  }, [data, fid, mode]);

  if (!fid) {
    return <section className="card"><h3 style={{ marginTop: 0 }}>Best score over time</h3>
      <p className="muted">No history for this domain's sources yet.</p></section>;
  }
  const feed = data.feeds[fid];
  const label = (g: string) => (mode === "by_weights" ? (g === "open" ? "Open weights" : "Closed weights") : g);
  return (
    <section className="card">
      <h3 style={{ marginTop: 0 }}>Best score over time</h3>
      <div className="controls">
        <label>Split
          <select value={mode} onChange={(e) => setMode(e.target.value as "by_lab" | "by_weights")}>
            <option value="by_lab">By lab (five highest today)</option>
            <option value="by_weights">Open versus closed weights</option>
          </select>
        </label>
        {feeds.length > 1 && (
          <label>Leaderboard
            <select value={fid} onChange={(e) => setFeedId(e.target.value)}>
              {feeds.map((f) => <option key={f} value={f}>{data.feeds[f].label}</option>)}
            </select>
          </label>
        )}
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 28, left: 4 }}>
            <CartesianGrid stroke="var(--line)" />
            <XAxis dataKey="date" tick={AXIS} tickFormatter={(d: string) => d.slice(0, 7)} minTickGap={24}
              label={{ value: "Leaderboard date (last one each month)", position: "insideBottom", offset: -16, fontSize: 12, fill: "currentColor" }} />
            <YAxis domain={["auto", "auto"]} tick={AXIS} width={52}
              label={{ value: `Highest ${feed.metric.toLowerCase()}`, angle: -90, position: "insideLeft", fontSize: 12, fill: "currentColor", style: { textAnchor: "middle" } }} />
            <Tooltip formatter={(v, n) => [Number(v).toFixed(0), label(String(n))]} labelFormatter={(d) => String(d)} />
            <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} formatter={(v) => label(String(v))} />
            {groups.map((g, i) => (
              <Line key={g} type="monotone" dataKey={g} name={g} stroke={SERIES[i]} strokeWidth={2} dot={false}
                connectNulls isAnimationActive={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="muted">
        Source: {sourceName(data, fid)}, {feed.label}, retrieved {sourceDate(data, fid)}. Ratings are as published on each
        date; Arena re-fits ratings over time, so small shifts between dates are not all model changes.
      </p>
    </section>
  );
}
