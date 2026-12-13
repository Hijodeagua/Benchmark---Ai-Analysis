export type Source = {
  name: string; url: string; license: string; attribution: string;
  status: "ok" | "failed" | "skipped" | "schema_changed"; message: string;
  retrieved_at: string | null; data_as_of: string | null; last_success: string | null;
};
export type Model = {
  name: string; lab: string; release_date: string | null; open_weights: boolean | null;
  family: string; provisional: boolean;
};
export type FeedEntry = { model_id: string; score: number; se: number | null; tier: number; source_name: string };
export type Feed = {
  source: string; label: string; metric: string; unit: string; higher_is_better: boolean;
  method: "uncertainty" | "bands"; entries: FeedEntry[];
};
export type DomainEntry = {
  model_id: string; tier: number; grade?: number; feeds: Record<string, number>;
  support: { agree: number; total: number; uncertainty_feeds: number };
};
export type Domain = {
  id: string; name: string; status: "active" | "placeholder"; feeds: string[];
  feeds_with_data: string[];
  stale_feeds?: string[]; weak_feeds?: string[]; headline?: string | null; entries: DomainEntry[]; top_point_estimate: Record<string, string>;
};
export type PricePoint = { input: number | null; output: number | null; blended: number | null; tps: number | null };
export type HistoryRow = { date: string; group: string; best: number; model: string };
export type Latest = {
  schema_version: string; data_date: string; generated_at: string;
  sources: Record<string, Source>; models: Record<string, Model>; feeds: Record<string, Feed>;
  domains: Domain[]; prices: Record<string, Record<string, PricePoint>>;
  history: Record<string, { by_lab: HistoryRow[]; by_weights: HistoryRow[] }>;
  spotlight?: { recent: SpotCard[] };
  registry: { models_shown: number; matched_in_2plus_sources: number; unmatched: Record<string, number> };
};
export type Ref = { model_id: string; name: string } | null;
export type Changes = {
  schema_version: string; date: string; previous_date: string | null; generated_at: string;
  new_models: { model_id: string; name: string; lab: string; domains: string[] }[];
  tier_changes: { domain: string; model_id: string; name: string; from: number; to: number }[];
  price_changes: { model_id: string; name: string; source: string; field: string; from: number; to: number; pct: number }[];
  new_leaders: { domain: string; feed: string; previous: Ref; current: Ref }[];
  sources_failed: { source: string; status: string; message: string; last_success: string | null }[];
  counts: Record<string, number>;
};

export type SpotTier = { domain: string; tier: number; grade?: number; support: { agree: number; total: number; uncertainty_feeds: number } };
export type SpotLink = { title: string; url: string; publisher?: string; date?: string };
export type SpotCard = {
  model_id: string; name: string; lab: string; release_date: string; open_weights: boolean | null;
  tiers: SpotTier[]; links: SpotLink[];
  predecessor: { model_id: string; name: string; release_date: string; tiers: SpotTier[] } | null;
};
