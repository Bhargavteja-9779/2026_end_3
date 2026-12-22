"""Controlled simulation of group-structured pipeline selection.

The real benchmarks give ground truth but fix G, K and the correlation
structure.  This simulation varies them to test the *mechanism* claimed in the
paper: that the group-level winner's curse is heteroscedastic across
candidates, so that argmin selection preferentially picks candidates with a
large group-interaction variance.

Generative model (losses, lower is better)::

    S[g, k] = mu_k + b_g + sigma_k * e_gk
    new-group loss of candidate k = mu_k + b_new + sigma_k * e_new

with ``mu_k ~ N(0, tau^2)`` the intrinsic quality, ``b_g ~ N(0, omega^2)`` the
group difficulty shared by all candidates, and ``e`` carrying a block
correlation ``rho`` across candidates to mimic the correlation induced by
shared folds.  ``sigma_k`` is drawn log-uniformly over a range controlled by
``het`` so that stability varies across candidates, as it does in practice.

The target of inference is ``mu_k`` (expected loss on a new group).
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from ..selection.rules import RULES

SIM_RULES = ["cv_argmin", "one_se", "tt_correct", "bbc_group", "nested_logo",
             "geb_select", "geb_noshrink", "geb_homoscedastic", "geb_naive_keff"]


def _nested_outer_from_S(S: np.ndarray) -> np.ndarray:
    G = S.shape[0]
    out = np.full(G, np.nan)
    for g in range(G):
        rest = np.delete(S, g, axis=0)
        k = int(np.argmin(rest.mean(axis=0)))
        out[g] = S[g, k]
    return out


def simulate_once(G: int, K: int, tau: float, omega: float, rho: float,
                  het: float, n_clusters: int, rng) -> List[Dict]:
    mu = rng.normal(0.0, tau, size=K)
    sigma = np.exp(rng.uniform(-het, het, size=K))
    b = rng.normal(0.0, omega, size=G)

    cluster = rng.integers(0, max(n_clusters, 1), size=K)
    def draw_eps(n_rows):
        shared = rng.normal(size=(n_rows, max(n_clusters, 1)))
        indep = rng.normal(size=(n_rows, K))
        return np.sqrt(rho) * shared[:, cluster] + np.sqrt(1 - rho) * indep

    S = mu[None, :] + b[:, None] + sigma[None, :] * draw_eps(G)

    # truth on many fresh groups: expected new-group loss is mu_k
    n_new = 400
    b_new = rng.normal(0.0, omega, size=n_new)
    eps_new = draw_eps(n_new)
    new_losses = mu[None, :] + b_new[:, None] + sigma[None, :] * eps_new
    true_expected = mu                      # analytic target
    one_new_group = new_losses[0]           # a single realised deployment

    nested = _nested_outer_from_S(S)
    rows = []
    for name in SIM_RULES:
        r = RULES[name](S, seed=int(rng.integers(1 << 30)), nested_outer=nested,
                        complexity=np.arange(K, dtype=float), task="regression")
        k = int(r.index)
        cov = None
        if r.lo is not None and r.hi is not None:
            cov = bool(r.lo <= one_new_group[k] <= r.hi)
        rows.append({
            "G": G, "K": K, "tau": tau, "omega": omega, "rho": rho,
            "het": het, "n_clusters": n_clusters, "rule": name,
            "selected": k,
            "true_expected_loss_selected": float(true_expected[k]),
            "regret_vs_best": float(true_expected[k] - true_expected.min()),
            "sigma_selected": float(sigma[k]),
            "sigma_mean": float(sigma.mean()),
            "sigma_rank_selected": float(np.mean(sigma < sigma[k])),
            "estimate": float(r.estimate),
            "realised_one_group_loss": float(one_new_group[k]),
            "optimism_vs_expected": float(r.estimate - true_expected[k]),
            "interval_covers_one_group": cov,
            "interval_width": (float(r.hi - r.lo)
                               if r.lo is not None and r.hi is not None else None),
        })
    return rows


def run_simulation(n_rep: int = 200, seed: int = 20260101,
                   n_jobs: int = 1) -> pd.DataFrame:
    """Sweep the design grid; ``n_rep`` replications per configuration."""
    configs = []
    base = dict(tau=0.30, omega=0.50, rho=0.60, het=0.7, n_clusters=8)
    for G in [4, 5, 6, 8, 10, 20]:
        configs.append({**base, "G": G, "K": 240})
    for K in [20, 60, 240, 960]:
        configs.append({**base, "G": 6, "K": K})
    for rho in [0.0, 0.3, 0.6, 0.9]:
        configs.append({**base, "G": 6, "K": 240, "rho": rho})
    for het in [0.0, 0.35, 0.7, 1.2]:
        configs.append({**base, "G": 6, "K": 240, "het": het})
    for tau in [0.1, 0.3, 0.6]:
        configs.append({**base, "G": 6, "K": 240, "tau": tau})

    def do(ci, cfg):
        rng = np.random.default_rng(seed + 9973 * ci)
        out = []
        for rep in range(n_rep):
            for r in simulate_once(rng=rng, **cfg):
                r["config_id"] = ci
                r["rep"] = rep
                out.append(r)
        return out

    if n_jobs != 1:
        from joblib import Parallel, delayed
        packs = Parallel(n_jobs=n_jobs)(delayed(do)(ci, c)
                                        for ci, c in enumerate(configs))
    else:
        packs = [do(ci, c) for ci, c in enumerate(configs)]
    return pd.DataFrame([r for p in packs for r in p])
