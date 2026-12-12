import type { Feed, Latest } from "./types";

export const Z90 = 1.645;

export function fmtScore(feed: Feed, v: number): string {
  if (feed.unit === "share") return `${(v * 100).toFixed(1)}%`;
  if (feed.unit === "usd_per_mtok") return `$${v < 1 ? v.toFixed(3) : v.toFixed(2)}`;
  if (feed.unit === "tokens_per_s") return `${v.toFixed(0)} tok/s`;
  return v.toFixed(0);
}

export function fmtInterval(feed: Feed, score: number, se: number | null): string {
  if (se == null) return fmtScore(feed, score);
  const half = Z90 * se;
  const h = feed.unit === "share" ? `${(half * 100).toFixed(1)}` : half.toFixed(feed.unit === "points" ? 0 : 2);
  return `${fmtScore(feed, score)} ± ${h}`;
}

export function sourceName(data: Latest, feedId: string): string {
  const s = data.sources[data.feeds[feedId]?.source ?? feedId.split(":")[0]];
  return s ? s.name : feedId;
}

export function sourceDate(data: Latest, feedId: string): string {
  const s = data.sources[data.feeds[feedId]?.source ?? feedId.split(":")[0]];
  return s?.retrieved_at?.slice(0, 10) ?? data.data_date;
}

export function weightsLabel(v: boolean | null): string {
  return v === true ? "Open" : v === false ? "Closed" : "Unknown";
}

export function priceOf(data: Latest, mid: string): number | null {
  const p = data.prices[mid];
  if (!p) return null;
  return p.aa?.blended ?? p.openrouter?.blended ?? null;
}

// Colour-blind-safe categorical palette (Okabe-Ito plus greys).
export const PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#000000", "#999999"];
