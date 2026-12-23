"""Pipeline-selection rules operating on a group-by-candidate loss matrix.

Every rule receives the matrix ``S`` of shape (G_inner, K) whose entry
``S[g, k]`` is the loss of candidate ``k`` when it is trained on all inner
groups except ``g`` and evaluated on group ``g`` (leave-one-group-out
cross-validation), and returns a :class:`SelectionResult`:

* ``index``    - the selected candidate,
* ``estimate`` - the rule's own estimate of the loss the selected pipeline will
  incur on a *new, unseen group*,
* ``lo``/``hi``- an optional interval for that quantity.

The distinction between *selection* and *estimation* is deliberate: current
chemometric practice reports the cross-validated loss of the selected
candidate, which is simultaneously the selection criterion and the reported
performance, and is therefore biased.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional

import numpy as np

__all__ = ["SelectionResult", "RULES", "register_rule", "effective_n_candidates"]


@dataclass
class SelectionResult:
    index: int
    estimate: float
    lo: Optional[float] = None
    hi: Optional[float] = None
    diagnostics: Dict[str, float] = None

    def __post_init__(self):
        if self.diagnostics is None:
            self.diagnostics = {}


RULES: Dict[str, Callable] = {}


def register_rule(name: str):
    def deco(fn):
        RULES[name] = fn
        return fn
    return deco


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def _group_weights(group_sizes: Optional[np.ndarray], G: int) -> np.ndarray:
    """Equal weight per group: a new deployment group is one draw, whatever
    its size.  (Size weighting would make the estimate answer a different
    question - mean loss over pooled samples - and is reported separately.)"""
    return np.full(G, 1.0 / G)


def effective_n_candidates(S: np.ndarray) -> float:
    """Effective number of independent candidates from the score matrix.

    Candidates evaluated on the same folds have correlated losses; the number
    of *independent* lotteries driving the winner's curse is therefore smaller
    than K.  Estimated as the participation ratio of the eigenvalues of the
    candidate correlation matrix, ``(sum λ)^2 / sum λ^2``.
    """
    G, K = S.shape
    if G < 3 or K < 2:
        return float(K)
    R = S - S.mean(axis=1, keepdims=True)      # remove group difficulty
    sd = R.std(axis=0, ddof=1)
    good = sd > 1e-12
    if good.sum() < 2:
        return float(K)
    Z = (R[:, good] - R[:, good].mean(axis=0)) / sd[good]
    C = np.corrcoef(Z, rowvar=False)
    C = np.nan_to_num(C, nan=0.0)
    ev = np.linalg.eigvalsh(C)
    ev = np.clip(ev, 0, None)
    if ev.sum() <= 0:
        return float(K)
    return float(ev.sum() ** 2 / np.sum(ev ** 2))


def _two_way(S: np.ndarray):
    """Additive two-way decomposition S = m + row(group) + col(candidate) + resid."""
    m = S.mean()
    row = S.mean(axis=1) - m
    col = S.mean(axis=0) - m
    resid = S - (m + row[:, None] + col[None, :])
    return m, row, col, resid


# --------------------------------------------------------------------------
# baseline rules
# --------------------------------------------------------------------------

@register_rule("cv_argmin")
def cv_argmin(S: np.ndarray, **kw) -> SelectionResult:
    """Current practice: pick the best mean CV loss and report that loss."""
    w = _group_weights(kw.get("group_sizes"), S.shape[0])
    mean = w @ S
    k = int(np.argmin(mean))
    return SelectionResult(k, float(mean[k]),
                           diagnostics={"k_eff": effective_n_candidates(S)})


@register_rule("one_se")
def one_se(S: np.ndarray, complexity: Optional[np.ndarray] = None,
           **kw) -> SelectionResult:
    """One-standard-error rule: most parsimonious candidate within 1 SE."""
    G = S.shape[0]
    mean = S.mean(axis=0)
    se = S.std(axis=0, ddof=1) / np.sqrt(G)
    kbest = int(np.argmin(mean))
    thresh = mean[kbest] + se[kbest]
    ok = np.where(mean <= thresh)[0]
    if complexity is None:
        k = int(ok[np.argmin(mean[ok])])
    else:
        k = int(ok[np.argmin(complexity[ok])])
    return SelectionResult(k, float(mean[k]))


@register_rule("tt_correct")
def tt_correct(S: np.ndarray, **kw) -> SelectionResult:
    """Tibshirani & Tibshirani (2009) bias correction for the CV minimum.

    Selection is unchanged (argmin); the *estimate* is inflated by the mean
    over folds of the gap between the loss of the globally selected candidate
    and the loss of the fold-wise best candidate.
    """
    mean = S.mean(axis=0)
    k = int(np.argmin(mean))
    per_fold_gap = S[:, k] - S.min(axis=1)
    bias = float(np.mean(per_fold_gap))
    return SelectionResult(k, float(mean[k] + bias),
                           diagnostics={"tt_bias": bias})


@register_rule("bbc_sample")
def bbc_sample(S: np.ndarray, sample_losses: Optional[np.ndarray] = None,
               n_boot: int = 500, seed: int = 0, alpha: float = 0.10,
               **kw) -> SelectionResult:
    """Bootstrap Bias Corrected CV (Tsamardinos et al., 2018), sample level.

    Resamples *samples* of the pooled out-of-fold prediction matrix, re-runs
    the argmin on the in-bag part and evaluates it out-of-bag.  This is the
    reference bias-correction method from the machine-learning literature; it
    assumes exchangeable samples, an assumption that group structure breaks.
    """
    if sample_losses is None:
        return cv_argmin(S, **kw)
    L = np.asarray(sample_losses)          # (n_samples, K) per-sample losses
    n = L.shape[0]
    rng = np.random.default_rng(seed)
    est = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        oob = np.setdiff1d(np.arange(n), np.unique(idx), assume_unique=False)
        if len(oob) == 0:
            continue
        kb = int(np.argmin(L[idx].mean(axis=0)))
        est.append(L[oob][:, kb].mean())
    mean = S.mean(axis=0)
    k = int(np.argmin(mean))
    if not est:
        return SelectionResult(k, float(mean[k]))
    est = np.asarray(est)
    val = float(est.mean())
    qs = [alpha / 2.0, 1.0 - alpha / 2.0]
    if kw.get("task") == "regression":
        val = float(np.sqrt(max(val, 0.0)))     # per-sample losses are squared
        lo, hi = (float(np.sqrt(max(q, 0.0))) for q in np.quantile(est, qs))
    else:
        lo, hi = (float(q) for q in np.quantile(est, qs))
    return SelectionResult(k, val, lo, hi)


@register_rule("bbc_group")
def bbc_group(S: np.ndarray, n_boot: int = 2000, seed: int = 0,
              alpha: float = 0.10, **kw) -> SelectionResult:
    """Group-level analogue of BBC-CV: bootstrap whole groups.

    This is the natural fix a careful analyst would apply when samples are not
    exchangeable, and is therefore the most important baseline for the
    proposed estimator.  With few groups the out-of-bag set is tiny, which is
    exactly the regime this work targets.
    """
    G = S.shape[0]
    rng = np.random.default_rng(seed)
    est = []
    sel = []
    for _ in range(n_boot):
        idx = rng.integers(0, G, G)
        oob = np.setdiff1d(np.arange(G), np.unique(idx))
        if len(oob) == 0:
            continue
        kb = int(np.argmin(S[idx].mean(axis=0)))
        est.append(S[oob][:, kb].mean())
        sel.append(kb)
    mean = S.mean(axis=0)
    k = int(np.argmin(mean))
    if not est:
        return SelectionResult(k, float(mean[k]))
    est = np.asarray(est)
    lo, hi = np.quantile(est, [alpha / 2.0, 1.0 - alpha / 2.0])
    return SelectionResult(k, float(est.mean()), float(lo), float(hi),
                           diagnostics={"n_oob_draws": float(len(est))})


@register_rule("nested_logo")
def nested_logo(S: np.ndarray, nested_outer: Optional[np.ndarray] = None,
                alpha: float = 0.10, **kw) -> SelectionResult:
    """Nested leave-one-group-out CV.

    ``nested_outer[g]`` is the loss on held-out inner group ``g`` of the
    candidate selected using the remaining inner groups.  Its mean is an
    (approximately) unbiased estimate of the loss of the *selection procedure*
    on a new group.  Selection itself remains the argmin on all inner groups.
    """
    mean = S.mean(axis=0)
    k = int(np.argmin(mean))
    if nested_outer is None:
        return SelectionResult(k, float(mean[k]))
    no = np.asarray(nested_outer, dtype=float)
    no = no[np.isfinite(no)]
    if no.size == 0:
        return SelectionResult(k, float(mean[k]))
    m = float(no.mean())
    se = float(no.std(ddof=1) / np.sqrt(len(no))) if len(no) > 1 else float("nan")
    if not np.isfinite(se):
        return SelectionResult(k, m)
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(len(no) - 1, 1)))
    return SelectionResult(k, m, m - z * se, m + z * se)


@register_rule("oracle")
def oracle(S: np.ndarray, oracle_losses: Optional[np.ndarray] = None,
           **kw) -> SelectionResult:
    """Upper bound: the candidate with the best true new-group loss.

    Not available in practice; reported only to bound how much performance is
    left on the table by every realisable rule.
    """
    if oracle_losses is None:
        return cv_argmin(S, **kw)
    k = int(np.nanargmin(oracle_losses))
    return SelectionResult(k, float(np.nanmin(oracle_losses)))


# --------------------------------------------------------------------------
# proposed rule
# --------------------------------------------------------------------------

@register_rule("geb_select")
def geb_select(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Group Empirical-Bayes selection (proposed).

    Model for the loss of candidate ``k`` on group ``g``::

        S[g, k] = mu_k + b_g + e_gk ,   e_gk ~ N(0, sigma_k^2)

    where ``b_g`` is group difficulty (shared by all candidates) and
    ``sigma_k^2`` is the candidate-specific *group-interaction* variance, i.e.
    how unstable candidate ``k`` is across groups.  Two consequences drive the
    rule:

    1. The sampling error of the group-mean loss, ``sigma_k / sqrt(G)``, is
       **heteroscedastic across candidates**.  Taking the argmin therefore
       preferentially selects unstable candidates, so the winner's curse is
       candidate-specific rather than a single additive constant.
    2. The right target for deployment is the posterior mean of ``mu_k``, not
       the observed minimum.  Shrinking each ``mu_hat_k`` toward the grand mean
       by an amount proportional to its own noise removes that preference.

    ``mu_k`` is given a normal prior ``N(m, tau^2)`` whose hyper-parameters are
    estimated by method of moments across candidates, with the candidate count
    replaced by the *effective* number of independent candidates to account for
    the strong correlation induced by shared folds.  Selection is the argmin of
    the posterior mean; the reported interval is the posterior-predictive
    interval for a new group.
    """
    S = np.asarray(S, dtype=float)
    G, K = S.shape
    if G < 3:
        return cv_argmin(S, **kw)

    m_all, row, col, resid = _two_way(S)
    mu_hat = S.mean(axis=0)                       # per-candidate mean loss

    # candidate-specific interaction variance, from the residual after
    # removing additive group difficulty
    dof = max(G - 1, 1)
    sigma2_k = np.maximum((resid ** 2).sum(axis=0) / dof, 1e-18)

    # stabilise candidate variances by shrinking toward their pooled value
    pooled = float(np.mean(sigma2_k))
    w_var = dof / (dof + 2.0)
    sigma2_k = w_var * sigma2_k + (1.0 - w_var) * pooled

    v_k = sigma2_k / G                            # sampling var of mu_hat_k

    # method-of-moments prior variance, using effective candidate count
    k_eff = max(effective_n_candidates(S), 2.0)
    m_prior = float(np.mean(mu_hat))
    spread = float(np.mean((mu_hat - m_prior) ** 2)) * k_eff / max(k_eff - 1.0, 1.0)
    tau2 = max(spread - float(np.mean(v_k)), 0.0)

    shrink = tau2 / (tau2 + v_k)                  # per-candidate shrinkage
    mu_eb = m_prior + shrink * (mu_hat - m_prior)

    k = int(np.argmin(mu_eb))

    # posterior-predictive interval for the loss on one new group
    post_var = shrink[k] * v_k[k]                 # posterior var of mu_k
    pred_sd = float(np.sqrt(post_var + sigma2_k[k]))
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(G - 1, 1)))
    est = float(mu_eb[k])
    return SelectionResult(
        k, est, est - z * pred_sd, est + z * pred_sd,
        diagnostics={
            "k_eff": float(k_eff), "tau2": float(tau2),
            "shrink_selected": float(shrink[k]),
            "sigma2_selected": float(sigma2_k[k]),
            "mean_shrink": float(np.mean(shrink)),
            "pred_sd": pred_sd,
        },
    )


@register_rule("geb_noshrink")
def geb_noshrink(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Ablation: predictive interval from the random-effects model but **no**
    empirical-Bayes shrinkage of the candidate means (selection = argmin)."""
    S = np.asarray(S, dtype=float)
    G = S.shape[0]
    if G < 3:
        return cv_argmin(S, **kw)
    _, _, _, resid = _two_way(S)
    sigma2_k = np.maximum((resid ** 2).sum(axis=0) / max(G - 1, 1), 1e-18)
    mu_hat = S.mean(axis=0)
    k = int(np.argmin(mu_hat))
    pred_sd = float(np.sqrt(sigma2_k[k] * (1.0 + 1.0 / G)))
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(G - 1, 1)))
    est = float(mu_hat[k])
    return SelectionResult(k, est, est - z * pred_sd, est + z * pred_sd)


@register_rule("geb_homoscedastic")
def geb_homoscedastic(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Ablation: empirical-Bayes shrinkage with a **single pooled** candidate
    variance, i.e. ignoring the heteroscedasticity of the winner's curse."""
    S = np.asarray(S, dtype=float)
    G, K = S.shape
    if G < 3:
        return cv_argmin(S, **kw)
    _, _, _, resid = _two_way(S)
    sigma2 = float(np.maximum((resid ** 2).sum() / max((G - 1) * (K - 1), 1), 1e-18))
    mu_hat = S.mean(axis=0)
    v = sigma2 / G
    k_eff = max(effective_n_candidates(S), 2.0)
    m_prior = float(np.mean(mu_hat))
    spread = float(np.mean((mu_hat - m_prior) ** 2)) * k_eff / max(k_eff - 1.0, 1.0)
    tau2 = max(spread - v, 0.0)
    shrink = tau2 / (tau2 + v)
    mu_eb = m_prior + shrink * (mu_hat - m_prior)
    k = int(np.argmin(mu_eb))
    pred_sd = float(np.sqrt(shrink * v + sigma2))
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(G - 1, 1)))
    est = float(mu_eb[k])
    return SelectionResult(k, est, est - z * pred_sd, est + z * pred_sd)


@register_rule("geb_naive_keff")
def geb_naive_keff(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Ablation: as ``geb_select`` but using K instead of the effective number
    of independent candidates when estimating the prior variance."""
    S = np.asarray(S, dtype=float)
    G, K = S.shape
    if G < 3:
        return cv_argmin(S, **kw)
    _, _, _, resid = _two_way(S)
    dof = max(G - 1, 1)
    sigma2_k = np.maximum((resid ** 2).sum(axis=0) / dof, 1e-18)
    pooled = float(np.mean(sigma2_k))
    w_var = dof / (dof + 2.0)
    sigma2_k = w_var * sigma2_k + (1.0 - w_var) * pooled
    mu_hat = S.mean(axis=0)
    v_k = sigma2_k / G
    m_prior = float(np.mean(mu_hat))
    spread = float(np.mean((mu_hat - m_prior) ** 2)) * K / max(K - 1.0, 1.0)
    tau2 = max(spread - float(np.mean(v_k)), 0.0)
    shrink = tau2 / (tau2 + v_k)
    mu_eb = m_prior + shrink * (mu_hat - m_prior)
    k = int(np.argmin(mu_eb))
    post_var = shrink[k] * v_k[k]
    pred_sd = float(np.sqrt(post_var + sigma2_k[k]))
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(G - 1, 1)))
    est = float(mu_eb[k])
    return SelectionResult(k, est, est - z * pred_sd, est + z * pred_sd)


# --------------------------------------------------------------------------
# group-robust criteria
#
# If selecting the lowest mean group loss favours group-fragile pipelines, the
# obvious repair is to select on a criterion that penalises instability
# directly.  These rules make that family explicit so the claim can be tested
# rather than asserted.  All of them read the same matrix S and cost
# microseconds; none of them needs a model to be refitted.
# --------------------------------------------------------------------------

def _predictive_interval(S: np.ndarray, k: int, alpha: float) -> SelectionResult:
    """Mean group loss of candidate ``k`` with a t interval for a new group."""
    G = S.shape[0]
    col = S[:, k]
    m = float(col.mean())
    sd = float(col.std(ddof=1)) if G > 1 else float("nan")
    if not np.isfinite(sd):
        return SelectionResult(k, m)
    from scipy import stats
    z = float(stats.t.ppf(1.0 - alpha / 2.0, df=max(G - 1, 1)))
    half = z * sd * np.sqrt(1.0 + 1.0 / G)       # predictive, not for the mean
    return SelectionResult(k, m, m - half, m + half,
                           diagnostics={"group_sd_selected": sd})


def _sd_penalty_rule(lam: float):
    def rule(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
        S = np.asarray(S, dtype=float)
        G = S.shape[0]
        if G < 2:
            return cv_argmin(S, **kw)
        crit = S.mean(axis=0) + lam * S.std(axis=0, ddof=1)
        return _predictive_interval(S, int(np.argmin(crit)), alpha)
    rule.__name__ = f"sd_penalty_{lam}"
    rule.__doc__ = (
        f"Select argmin of mean + {lam} x between-group standard deviation.\n\n"
        "A direct, assumption-free way to prefer pipelines that transfer\n"
        "stably: it trades expected loss against group-to-group variability at\n"
        "a fixed exchange rate instead of estimating a shrinkage weight.")
    return rule


for _lam in (0.25, 0.5, 1.0):
    register_rule(f"sd_penalty_{_lam:g}")(_sd_penalty_rule(_lam))


@register_rule("worst_group")
def worst_group(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Minimax over groups: select the candidate with the best worst group.

    The distributionally-robust choice.  With few groups the maximum is a noisy
    statistic, which is precisely why it needs testing rather than assuming.
    """
    S = np.asarray(S, dtype=float)
    return _predictive_interval(S, int(np.argmin(S.max(axis=0))), alpha)


@register_rule("median_group")
def median_group(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Select the best median group loss: robust to one anomalous group."""
    S = np.asarray(S, dtype=float)
    return _predictive_interval(S, int(np.argmin(np.median(S, axis=0))), alpha)


@register_rule("rank_mean")
def rank_mean(S: np.ndarray, alpha: float = 0.10, **kw) -> SelectionResult:
    """Select the best mean *rank* across groups.

    Scale-free aggregation: a candidate must be consistently well placed rather
    than excellent on the groups that happen to be easy for it.
    """
    from scipy import stats as _st
    S = np.asarray(S, dtype=float)
    ranks = _st.rankdata(S, axis=1).mean(axis=0)
    return _predictive_interval(S, int(np.argmin(ranks)), alpha)
