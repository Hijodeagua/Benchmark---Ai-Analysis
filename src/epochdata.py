"""Shared loading and run-structure inference for Epoch AI's internal-run files."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "benchmark_data"
PROCESSED = ROOT / "data" / "processed"

SCORE_COL = "Best score (across scorers)"
K_MAX = 16


@dataclass(frozen=True)
class Benchmark:
    key: str
    file: str
    name: str
    n_questions: int


# Benchmarks chosen in reports/data_audit.md. n_questions is not in the download; it is
# inferred from score denominators in src/audit.py and asserted against the data there.
CHOSEN = [
    Benchmark("gpqa_diamond", "gpqa_diamond.csv", "GPQA Diamond", 198),
    Benchmark("otis_mock_aime", "otis_mock_aime_2024_2025.csv", "OTIS Mock AIME 2024-2025", 45),
    Benchmark("math_level_5", "math_level_5.csv", "MATH Level 5", 1324),
]


def internal_files(raw_dir: Path = RAW_DIR) -> list[Path]:
    skip = {"benchmark_metadata.csv", "model_metadata.csv"}
    return sorted(p for p in raw_dir.glob("*.csv") if not p.name.endswith("_external.csv") and p.name not in skip)


def external_files(raw_dir: Path = RAW_DIR) -> list[Path]:
    return sorted(raw_dir.glob("*_external.csv"))


def infer_runs(score: float, stderr: float, n: int, k_max: int = K_MAX, tol: float = 1e-6) -> int:
    """Smallest K for which (score, stderr) is exactly consistent with 0/1 outcomes on
    n questions x K runs, where stderr = sd(question means, ddof=1) / sqrt(n).

    With c_i correct runs on question i: sum(c_i) = score*n*K and
    sum(c_i^2) = K^2 * (n(n-1) stderr^2 + n score^2) must both be integers of equal
    parity with sum(c_i) <= sum(c_i^2) <= K*sum(c_i). Returns 0 if no K <= k_max fits.

    The result is a lower bound that divides the true K: a K-run row also fits K/2 when
    both sums happen to be divisible (about 1 row in 8, see identification_rates).
    K = 1 is returned only if no question has mixed outcomes across runs.
    """
    if not (np.isfinite(score) and np.isfinite(stderr)):
        return 0
    for k in range(1, k_max + 1):
        x = score * n * k
        xr = round(x)
        if abs(x - xr) > tol:
            continue
        q = k * k * (n * (n - 1) * stderr**2 + n * score**2)
        qr = round(q)
        if abs(q - qr) > tol:
            continue
        if (qr - xr) % 2 or not (xr <= qr <= k * xr):
            continue
        return k
    return 0


def identification_rates(n: int, k: int, reps: int = 2000, seed: int = 0) -> dict[int, float]:
    """Share of simulated K-run rows for which infer_runs returns each value."""
    rng = np.random.default_rng([seed, n, k])
    out: dict[int, int] = {}
    for _ in range(reps):
        c = rng.binomial(k, rng.beta(0.6, 0.4, size=n)) / k
        r = infer_runs(c.mean(), c.std(ddof=1) / np.sqrt(n), n)
        out[r] = out.get(r, 0) + 1
    return {r: v / reps for r, v in sorted(out.items())}


def implied_n_single_run(score: pd.Series, stderr: pd.Series) -> pd.Series:
    """Question count implied by stderr if the row is one run of 0/1 outcomes."""
    with np.errstate(divide="ignore", invalid="ignore"):
        n = score * (1 - score) / stderr**2 + 1
    return n.replace([np.inf, -np.inf], np.nan)


def load_internal(file: str, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    return pd.read_csv(raw_dir / file)


def annotate(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """Add inferred run count and a structure label to one benchmark's rows.

    structure:
      verified   score and stderr match n questions x K runs exactly (K = smallest fit)
      degenerate every question right or every question wrong (stderr 0); K not identifiable
      unverified no K <= K_MAX fits (rounded entry, partial question set, or scorer mismatch)
    """
    out = pd.DataFrame(
        {
            "model_version": df["Model version"],
            "organization": df["Organization"],
            "release_date": df["Release date"],
            "started_at": df["Started at"],
            "score": df[SCORE_COL],
            "mean_score": df["mean_score"],
            "stderr": df["stderr"],
            "run_id": df["id"],
        }
    )
    k = np.array([infer_runs(s, e, n) for s, e in zip(out["score"], out["stderr"])])
    degenerate = (out["stderr"] == 0) & out["score"].isin([0.0, 1.0])
    out["structure"] = np.where(k == 0, "unverified", np.where(degenerate, "degenerate", "verified"))
    out["runs"] = np.where(out["structure"] == "verified", k, np.nan)
    out["n_questions"] = n
    return out


def build_analysis_set(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    frames = []
    for b in CHOSEN:
        a = annotate(load_internal(b.file, raw_dir), b.n_questions)
        a.insert(0, "benchmark", b.key)
        frames.append(a)
    return pd.concat(frames, ignore_index=True)
