"""Settings for phase 2 (launch registry and day-90 outcomes).

Rules come from PROTOCOL-2026-12-11.md and PROTOCOL-AMENDMENT-2026-12-12.md.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
TRACKER_REGISTRY = REPO / "tracker" / "data" / "registry"

USER_AGENT = "commentator-study/1.0 (one-off research pull; no scraping)"
HTTP_TIMEOUT = 120

ARENA_PARQUET_API = "https://huggingface.co/api/datasets/lmarena-ai/leaderboard-dataset/parquet/{config}/full"
EPOCH_ZIP = "https://epoch.ai/data/benchmark_data.zip"
OPENROUTER_DAILY = "https://openrouter.ai/api/v1/datasets/rankings-daily"
OPENROUTER_KEY_ENV = "OPENROUTER_API_KEY"
OPENROUTER_FLOOR = "2025-01-01"

BACKFILL_START = "2025-01-01"
BACKFILL_END = "2026-09-12"
OUTCOME_DAYS = 90
# A snapshot older than this many days before day 90 is flagged as stale.
STALE_GAP_DAYS = 30
TIER2_TOP_N = 10
ADOPTION_TOP_N = 10
ADOPTION_WINDOW_DAYS = 7

# Arena feeds as (config, category). Optional configs may be missing upstream.
ARENA_FEEDS = {
    "arena:text:overall": ("text_style_control", "overall"),
    "arena:text:coding": ("text_style_control", "coding"),
    "arena:text:math": ("text_style_control", "math"),
    "arena:text:creative_writing": ("text_style_control", "creative_writing"),
    "arena:webdev:overall": ("webdev", "overall"),
    "arena:vision:overall": ("vision_style_control", "overall"),
    "arena:agent:overall": ("agent", "overall"),
}
ARENA_OPTIONAL_CONFIGS = {"vision_style_control", "agent"}
# Agent leaderboards publish a score with an interval instead of a rating.
ARENA_RENAMES = {"score": "rating", "score_ci_lower": "rating_lower", "score_ci_upper": "rating_upper"}
TEXT_OVERALL = "arena:text:overall"

# Epoch feeds: first Epoch-run file (no _external suffix) whose name contains the pattern.
EPOCH_FEEDS = {
    "epoch:swe_bench_verified": "swe_bench_verified",
    "epoch:mirrorcode": "mirrorcode",
    "epoch:frontiermath": "frontiermath",
    "epoch:eci": "eci_scores",
}
EPOCH_SCORE_COLS = ["Best score (across scorers)", "ECI Score", "ECI score", "eci_score", "Score", "score"]
EPOCH_SE_COLS = ["stderr", "ECI stderr", "eci_stderr", "se"]

# Domains from protocol section 5.1. "filter" narrows the comparison set.
DOMAINS = {
    "general": {"primary": ["arena:text:overall"], "secondary": ["epoch:eci"]},
    "coding": {"primary": ["arena:webdev:overall", "arena:text:coding"], "secondary": ["epoch:swe_bench_verified"]},
    "agentic": {"primary": ["epoch:mirrorcode"], "secondary": ["arena:agent:overall"]},
    "math": {"primary": ["epoch:frontiermath"], "secondary": ["arena:text:math"]},
    "writing": {"primary": ["arena:text:creative_writing"], "secondary": []},
    "vision": {"primary": ["arena:vision:overall"], "secondary": []},
    "open_weights": {"primary": ["arena:text:overall"], "secondary": [], "filter": "open"},
}
# Scored only for launches whose day 90 falls after the domain's first dated result
# (amendment A9). Gaps here do not fail the go/no-go check.
PARTIAL_DOMAINS = {"agentic"}
# Listed in the protocol but with no open dated outcome source yet.
UNSCORED_DOMAINS = ["long_context", "price_performance"]

# Heuristic class prefill from the model name; every row is marked unreviewed.
SMALL_WORDS = ["nano", "mini", "lite", "haiku", "small", "tiny", "micro", "luna", "ember", "flash-lite", "8b", "4b", "3b"]
MID_WORDS = ["flash", "sonnet", "terra", "plus", "medium", "fast", "turbo", "air"]
