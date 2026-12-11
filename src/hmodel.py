"""Hierarchical model shared by model.py, simulate.py and the tests.

For one benchmark, with model version m in family g(m) released at time t_m:

    theta_m  ~ Normal(trend(t_m) + family_g(m), tau)        logit of true accuracy
    family_g ~ Normal(0, sigma_family)
    s_m      ~ quasi-Binomial(n_eff_m, inv_logit(theta_m))  s_m = score_m * n_eff_m

n_eff_m is the binomial sample size whose variance equals the published,
question-clustered standard error, so repeated runs on the same questions are not
counted as new questions. Estimates are pooled toward trend + family, not toward a
single benchmark mean.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd
from scipy.interpolate import BSpline

import numpyro

numpyro.enable_x64()
numpyro.set_host_device_count(4)

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import numpyro.distributions as dist  # noqa: E402
from jax.nn import log_sigmoid  # noqa: E402
from numpyro.infer import MCMC, NUTS  # noqa: E402

import epochdata as ed  # noqa: E402
from variance import effective_n  # noqa: E402

N_INTERIOR_KNOTS = 3
PRIOR_COEF_SD = 5.0
PRIOR_SCALE_SD = 2.0
ROBUST_DF = 4.0


@dataclass
class BenchData:
    key: str
    rows: pd.DataFrame          # one row per model version that enters the model
    dropped: pd.DataFrame       # rows left out, with a reason
    t: np.ndarray               # release date in years, centered
    t_center: float
    knots: np.ndarray           # interior spline knots, same units as t
    fam: np.ndarray             # family index per row
    n_fam: int
    succ: np.ndarray
    n_eff: np.ndarray


def family_map(raw_dir=ed.RAW_DIR) -> pd.Series:
    mm = pd.read_csv(raw_dir / "model_metadata.csv").dropna(subset=["model_version"])
    return mm.drop_duplicates("model_version").set_index("model_version")["model_group"]


def years(dates: pd.Series) -> np.ndarray:
    return ((pd.to_datetime(dates) - pd.Timestamp("2020-01-01")).dt.days / 365.25).to_numpy(float)


def prepare(aset: pd.DataFrame, key: str, families: pd.Series | None = None) -> BenchData:
    rows = aset[aset.benchmark == key].copy()
    families = family_map() if families is None else families
    rows["family"] = rows.model_version.map(families)
    rows["family"] = rows.family.fillna(rows.model_version)
    no_date = rows.release_date.isna()
    dropped = rows[no_date].assign(reason="no release date")
    rows = rows[~no_date].reset_index(drop=True)
    n = int(rows.n_questions.iloc[0])
    rows["n_eff"] = effective_n(rows.score, rows.stderr, n)
    rows["successes"] = rows.score * rows.n_eff
    t_raw = years(rows.release_date)
    t_center = float(np.mean(t_raw))
    t = t_raw - t_center
    knots = np.quantile(t, np.linspace(0, 1, N_INTERIOR_KNOTS + 2)[1:-1])
    codes, uniques = pd.factorize(rows.family)
    return BenchData(key, rows, dropped, t, t_center, knots, codes.astype(int), len(uniques),
                     rows.successes.to_numpy(float), rows.n_eff.to_numpy(float))


def design(t: np.ndarray, kind: str, knots: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Trend design matrix. linear: intercept + slope. spline: cubic B-spline basis."""
    if kind == "linear":
        return np.column_stack([np.ones_like(t), t])
    if kind == "spline":
        full = np.r_[[lo] * 4, knots, [hi] * 4]
        return BSpline.design_matrix(np.clip(t, lo, hi), full, 3).toarray()
    raise ValueError(kind)


def bench_design(d: BenchData, kind: str, t: np.ndarray | None = None) -> np.ndarray:
    return design(d.t if t is None else t, kind, d.knots, float(d.t.min()), float(d.t.max()))


def model(X, fam, succ, n_eff, n_fam=1, robust=False, use_family=True):
    n_rows, n_coef = X.shape
    beta = numpyro.sample("beta", dist.Normal(0.0, PRIOR_COEF_SD).expand([n_coef]).to_event(1))
    tau = numpyro.sample("tau", dist.HalfNormal(PRIOR_SCALE_SD))
    trend = numpyro.deterministic("trend", X @ beta)
    if use_family:
        sigma_family = numpyro.sample("sigma_family", dist.HalfNormal(PRIOR_SCALE_SD))
        with numpyro.plate("families", n_fam):
            family = numpyro.sample("family", dist.Normal(0.0, sigma_family))
        target = numpyro.deterministic("target", trend + family[fam])
    else:
        target = numpyro.deterministic("target", trend)
    with numpyro.plate("versions", n_rows):
        if robust:
            theta = numpyro.sample("theta", dist.StudentT(ROBUST_DF, target, tau))
        else:
            theta = numpyro.sample("theta", dist.Normal(target, tau))
    numpyro.factor("loglik", jnp.sum(succ * log_sigmoid(theta) + (n_eff - succ) * log_sigmoid(-theta)))


def init_values(X, n_fam, succ, n_eff):
    """Start every chain near the data: theta at the smoothed empirical logit."""
    p = (succ + 0.5) / (n_eff + 1.0)
    theta = np.log(p / (1 - p))
    beta, *_ = np.linalg.lstsq(X, theta, rcond=None)
    return {"beta": beta, "theta": theta, "family": np.zeros(n_fam), "sigma_family": 0.5, "tau": 0.5}


class Sampler:
    """Compiles once per data shape; refits with new data reuse the compiled kernel.
    n_fam, robust and use_family are fixed at construction because they shape the model."""

    def __init__(self, n_fam, robust=False, use_family=True, warmup=1500, draws=4000, chains=4, target_accept=0.9):
        self.n_fam, self.chains, self.use_family = n_fam, chains, use_family
        self.settings = {"chains": chains, "warmup": warmup, "draws": draws, "target_accept": target_accept}
        kernel = NUTS(partial(model, n_fam=n_fam, robust=robust, use_family=use_family), target_accept_prob=target_accept)
        self.mcmc = MCMC(kernel, num_warmup=warmup, num_samples=draws, num_chains=chains,
                         chain_method="parallel", progress_bar=False, jit_model_args=True)

    def run(self, X, fam, succ, n_eff, seed=0):
        init = init_values(np.asarray(X), self.n_fam, np.asarray(succ), np.asarray(n_eff))
        if not self.use_family:
            init = {k: v for k, v in init.items() if k not in ("family", "sigma_family")}
        init = {k: jnp.broadcast_to(jnp.asarray(v, dtype=float), (self.chains,) + np.shape(v)) for k, v in init.items()}
        self.mcmc.run(jax.random.PRNGKey(seed), jnp.asarray(X), jnp.asarray(fam), jnp.asarray(succ), jnp.asarray(n_eff),
                      init_params=_unconstrain(init), extra_fields=("diverging",))
        samples = {k: np.asarray(v) for k, v in self.mcmc.get_samples(group_by_chain=True).items()}
        extra = self.mcmc.get_extra_fields(group_by_chain=True)
        return samples, int(np.asarray(extra["diverging"]).sum())


def _unconstrain(init: dict) -> dict:
    out = dict(init)
    for name in ("sigma_family", "tau"):
        if name in out:
            out[name] = jnp.log(out[name])
    return out


def convergence(samples: dict) -> dict:
    """Worst rank-normalized R-hat and smallest bulk / tail ESS over all sampled parameters."""
    import arviz as az

    names = [k for k in ("beta", "tau", "sigma_family", "family", "theta") if k in samples]
    dt = az.from_dict({"posterior": {k: samples[k] for k in names}})
    worst = lambda ds, f: float(f([float(f(v.values)) for v in ds.data_vars.values()]))  # noqa: E731
    return {
        "max_rhat": worst(az.rhat(dt), np.nanmax),
        "min_ess_bulk": worst(az.ess(dt, method="bulk"), np.nanmin),
        "min_ess_tail": worst(az.ess(dt, method="tail"), np.nanmin),
        "n_parameters": int(sum(np.prod(samples[k].shape[2:], dtype=int) for k in names)),
    }


def flat(samples: dict, name: str) -> np.ndarray:
    """(chains, draws, ...) -> (chains*draws, ...)"""
    a = samples[name]
    return a.reshape((-1,) + a.shape[2:])


def expit(x):
    return 1.0 / (1.0 + np.exp(-x))
