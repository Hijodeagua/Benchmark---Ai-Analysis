"""Central configuration: source endpoints, domain definitions, tier settings.

Everything a nightly run depends on lives here so a schema or category rename
upstream is a one-line fix.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = DATA / "cache"
SNAPSHOTS = DATA / "snapshots"
REGISTRY = DATA / "registry"
REPORTS = ROOT / "reports"
PUBLIC_DATA = ROOT / "public" / "data"
SCHEMAS = Path(__file__).resolve().parent / "schemas"

HTTP_TIMEOUT = 60
USER_AGENT = "ai-model-tracker/1.0 (+nightly data refresh; no scraping)"

# Two-sided 90% interval on the difference of two scores.
TIER_Z = 1.645
MAX_TIERS = 4
# Score-band cut-offs (share of the source's score range) when a source has no
# uncertainty. Tier 1 >= 0.90, tier 2 >= 0.75, tier 3 >= 0.50, else tier 4.
BAND_CUTS = (0.90, 0.75, 0.50)
# Arena publishes 95% intervals; used only when variance is missing.
CI95_Z = 1.96

PRICE_CHANGE_THRESHOLD = 0.05

SOURCES = {
    "arena": {
        "name": "LMArena leaderboard dataset",
        "url": "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset",
        "license": "CC BY 4.0",
        "attribution": "LMArena (lmarena.ai), leaderboard-dataset on Hugging Face, CC BY 4.0",
        "parquet_api": "https://huggingface.co/api/datasets/lmarena-ai/leaderboard-dataset/parquet/{config}/{split}",
        "configs": ["text_style_control", "webdev", "agent"],
    },
    "epoch": {
        "name": "Epoch AI Benchmarking Hub",
        "url": "https://epoch.ai/benchmarks",
        "download": "https://epoch.ai/data/benchmark_data.zip",
        "license": "CC BY 4.0",
        "attribution": "Epoch AI, 'Capabilities & benchmarking', epoch.ai, CC BY",
    },
    "aa": {
        "name": "Artificial Analysis",
        "url": "https://artificialanalysis.ai/",
        "endpoint": "https://artificialanalysis.ai/api/v2/language/models",
        "license": "Free Data API, attribution required",
        "attribution": "Artificial Analysis (artificialanalysis.ai)",
        "key_env": "AA_API_KEY",
    },
    "openrouter": {
        "name": "OpenRouter public datasets",
        "url": "https://openrouter.ai/",
        "exports_index": "https://openrouter.ai/api/v1/datasets/exports/index.json",
        "benchmark_leaderboard": "https://openrouter.ai/api/v1/datasets/exports/benchmark-leaderboard/latest.csv",
        "models_endpoint": "https://openrouter.ai/api/v1/models",
        "license": "CC BY 4.0 (dataset exports)",
        "attribution": "Source: OpenRouter (openrouter.ai), licensed under CC BY 4.0",
        # /api/v1/models pricing is off until TW confirms the ToS reading
        # (see docs/sources.md). Flip to True once approved.
        "use_models_endpoint": False,
    },
}

# Each domain lists (source_id, feed_id) pairs. A feed is one ranked list from
# one source. "higher_is_better" defaults to True.
DOMAINS = [
    {"id": "coding", "name": "Coding", "status": "active",
     "headline": "arena:webdev:overall",
     "feeds": ["arena:webdev:overall", "arena:text_style_control:coding", "epoch:swe_bench_verified"]},
    {"id": "writing", "name": "Writing", "status": "active",
     "feeds": ["arena:text_style_control:creative_writing"]},
    {"id": "everyday", "name": "Everyday use", "status": "active",
     "feeds": ["arena:text_style_control:overall"]},
    {"id": "agentic", "name": "Agentic (benchmarks)", "status": "active",
     "headline": "arena:agent:overall",
     "feeds": ["arena:agent:overall", "epoch:agentic", "openrouter:tau2_airline"]},
    {"id": "cost_speed", "name": "Cost and speed", "status": "active",
     "feeds": ["aa:price_blended", "aa:output_speed", "openrouter:price"]},
    {"id": "agentic_usage", "name": "Agentic (applied usage)", "status": "placeholder", "feeds": []},
    {"id": "vibes", "name": "Vibes", "status": "placeholder", "feeds": []},
    {"id": "expert", "name": "Expert", "status": "placeholder", "feeds": []},
    {"id": "safety", "name": "Safety", "status": "placeholder", "feeds": []},
]

# Arena category labels differ between subsets and over time; first match wins.
ARENA_CATEGORY_ALIASES = {
    "overall": ["overall", "full", "default"],
    "coding": ["coding", "code", "coding_style_control"],
    "creative_writing": ["creative_writing", "creative-writing", "creative writing"],
}

# Epoch-run benchmark files used per feed (files without the _external suffix).
EPOCH_FEEDS = {
    "epoch:swe_bench_verified": "swe_bench_verified.csv",
    "epoch:agentic": "mirrorcode.csv",
}

# Lower is better for these feeds.
LOWER_IS_BETTER = {"aa:price_blended", "openrouter:price"}

# Display metadata for every feed. "log" feeds are banded on a log scale.
FEED_INFO = {
    "arena:webdev:overall": {"label": "Arena WebDev rating", "metric": "Arena rating", "unit": "points"},
    "arena:text_style_control:coding": {"label": "Arena text, coding category (style-controlled)", "metric": "Arena rating", "unit": "points"},
    "arena:text_style_control:creative_writing": {"label": "Arena text, creative writing (style-controlled)", "metric": "Arena rating", "unit": "points"},
    "arena:text_style_control:overall": {"label": "Arena text, overall (style-controlled)", "metric": "Arena rating", "unit": "points"},
    "arena:agent:overall": {"label": "Arena agent leaderboard", "metric": "Arena agent score", "unit": "points"},
    "epoch:swe_bench_verified": {"label": "SWE-bench Verified (Epoch-run)", "metric": "Share of tasks solved", "unit": "share"},
    "epoch:agentic": {"label": "MirrorCode long-horizon coding (Epoch-run)", "metric": "Share of tasks solved", "unit": "share"},
    "openrouter:tau2_airline": {"label": "tau2-bench airline (OpenRouter runs)", "metric": "Accuracy", "unit": "share"},
    "aa:price_blended": {"label": "Price, blended 3:1 input:output (Artificial Analysis)", "metric": "US dollars per million tokens", "unit": "usd_per_mtok", "log": True},
    "aa:output_speed": {"label": "Output speed (Artificial Analysis)", "metric": "Output tokens per second", "unit": "tokens_per_s"},
    "openrouter:price": {"label": "Price, blended 3:1 (OpenRouter list prices)", "metric": "US dollars per million tokens", "unit": "usd_per_mtok", "log": True},
}

SCHEMA_VERSION = "1.0"

# A feed whose newest scored model is this many days older than the newest model
# scored by any feed in the same domain is shown but does not vote on domain tiers.
STALE_FEED_DAYS = 90
# A feed that puts more than this share of its models in tier 1 is shown but does not vote.
WEAK_FEED_TIER1_SHARE = 0.5
# One display name per lab (keys: lowercase, alphanumerics only).
LAB_ALIASES = {
    "google": "Google DeepMind", "googledeepmind": "Google DeepMind", "meta": "Meta AI", "metaai": "Meta AI",
    "mistral": "Mistral AI", "mistralai": "Mistral AI", "moonshot": "Moonshot AI", "moonshotai": "Moonshot AI",
    "alibaba": "Alibaba (Qwen)", "qwen": "Alibaba (Qwen)", "alibabaqwen": "Alibaba (Qwen)", "zai": "Z.ai (Zhipu AI)",
    "zaizhipuai": "Z.ai (Zhipu AI)", "deepseek": "DeepSeek", "deepseekai": "DeepSeek", "xai": "xAI",
    "allenai": "Ai2", "ai2": "Ai2", "nvidia": "Nvidia", "amazon": "Amazon", "minimax": "MiniMax",
}
