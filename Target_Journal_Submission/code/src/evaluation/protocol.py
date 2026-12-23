"""Ground-truth protocol for measuring deployment optimism.

For one held-out *deployment* group ``g_out`` the protocol computes, using only
the remaining ("inner") groups, everything a selection rule could possibly see,
and separately the **true** loss of every candidate on ``g_out``.  Because the
true loss of *every* candidate is measured, the true loss of whichever
candidate a rule selects is known exactly, and no rule can be advantaged by the
evaluation.

Outputs per held-out group (all vectors indexed by candidate):

``S_logo``      (G_inner, K) leave-one-group-out loss matrix on inner groups
``cv_rand``     (F, K)       block-aware random K-fold CV loss on inner groups
``loss_in``     (K,)         loss on a held-out random (in-distribution) split
                             of the inner groups
``loss_out``    (K,)         loss on the held-out deployment group - the truth
``sample_loss`` (n_inner, K) pooled out-of-fold per-sample losses (for BBC-CV)
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np
from sklearn.model_selection import GroupKFold

from ..data.datasets import GroupedDataset
from ..models.pipeline_space import Candidate, _make_model
from ..preprocessing.chemometrics import make_preprocessor
from .metrics import loss as loss_fn
from .metrics import per_sample_loss


@dataclass
class OuterResult:
    dataset: str
    held_out_group: str
    n_inner: int
    n_out: int
    candidate_labels: List[str]
    S_logo: np.ndarray
    inner_group_names: List[str]
    cv_rand: np.ndarray
    loss_in: np.ndarray
    loss_out: np.ndarray
    sample_loss: Optional[np.ndarray] = None
    # per-sample losses of every candidate ON THE HELD-OUT GROUP.  These make
    # an *honest* headroom estimate possible: the minimum of K measured losses
    # is itself a lucky draw, so the oracle overstates what is attainable.
    # Splitting the held-out group lets the best candidate be chosen on one
    # half and scored on the other.
    sample_loss_out: Optional[np.ndarray] = None
    fit_seconds: float = 0.0
    notes: Dict[str, object] = field(default_factory=dict)


_FAILURES: List[tuple] = []


def _transform_block(prep_name: str, scaling: str, Xtr: np.ndarray,
                     Xte_list: Sequence[np.ndarray]):
    """Fit preprocessing + scaling on training rows only, apply to all blocks."""
    prep = make_preprocessor(prep_name)
    Ztr = prep.fit_transform(Xtr)
    Zte = [prep.transform(Xe) if len(Xe) else Xe.reshape(0, Ztr.shape[1])
           for Xe in Xte_list]
    if scaling in ("center", "autoscale"):
        mu = Ztr.mean(axis=0, keepdims=True)
        Ztr = Ztr - mu
        Zte = [z - mu if len(z) else z for z in Zte]
        if scaling == "autoscale":
            sd = Ztr.std(axis=0, keepdims=True)
            sd = np.where(sd < 1e-12, 1.0, sd)
            Ztr = Ztr / sd
            Zte = [z / sd if len(z) else z for z in Zte]
    return Ztr, Zte


def _fit_predict_group(candidates: List[Candidate], task: str, seed: int,
                       Xtr: np.ndarray, ytr: np.ndarray,
                       Xte_list: Sequence[np.ndarray]):
    """Fit every candidate on (Xtr, ytr); predict each block in ``Xte_list``.

    Candidates sharing a (preprocessing, scaling) pair reuse the transformed
    matrices; this changes nothing statistically - preprocessing is still fitted
    on training rows only - but removes redundant computation.
    """
    preds: Dict[int, List[np.ndarray]] = {}
    key_to_cands: Dict[tuple, List[Candidate]] = {}
    for c in candidates:
        key_to_cands.setdefault((c.preprocessing, c.scaling), []).append(c)

    for (prep_name, scaling), cands in key_to_cands.items():
        Ztr, Zte = _transform_block(prep_name, scaling, Xtr, Xte_list)
        for c in cands:
            try:
                mdl = _make_model(c.model_family, c.model_params, task, seed, 1)
                mdl.fit(Ztr, ytr)
                preds[c.cid] = [mdl.predict(z) if len(z) else np.array([])
                                for z in Zte]
            except Exception as exc:                      # pragma: no cover
                preds[c.cid] = [None for _ in Zte]
                _FAILURES.append((c.label, repr(exc)[:160]))
    return preds


def run_outer_group(ds: GroupedDataset, candidates: List[Candidate],
                    held_out_group, seed: int = 20260101,
                    n_rand_folds: int = 5, in_dist_frac: float = 0.25,
                    collect_sample_losses: bool = True,
                    n_jobs: int = 1) -> OuterResult:
    """Run the full protocol for one held-out deployment group."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    task = ds.task
    K = len(candidates)
    labels = [c.label for c in candidates]

    out_mask = ds.groups == held_out_group
    if not out_mask.any():                      # dtype mismatch guard
        out_mask = np.array([str(g) == str(held_out_group) for g in ds.groups])
    if not out_mask.any():
        raise ValueError(f"held-out group {held_out_group!r} matches no sample "
                         f"of dataset {ds.key}")
    inner_idx = np.where(~out_mask)[0]
    out_idx = np.where(out_mask)[0]
    Xin, yin = ds.X[inner_idx], ds.y[inner_idx]
    gin, bin_ = ds.groups[inner_idx], ds.blocks[inner_idx]
    Xout, yout = ds.X[out_idx], ds.y[out_idx]

    inner_groups = list(np.unique(gin))
    Gi = len(inner_groups)

    # ---- in-distribution holdout: block-disjoint random split of inner data
    ublocks = np.unique(bin_)
    perm = rng.permutation(len(ublocks))
    n_hold = max(1, int(round(in_dist_frac * len(ublocks))))
    hold_blocks = set(ublocks[perm[:n_hold]])
    in_hold = np.array([b in hold_blocks for b in bin_])
    # keep in-distribution holdout representative of inner group mix
    tr_in = np.where(~in_hold)[0]
    te_in = np.where(in_hold)[0]

    # ---- leave-one-group-out matrix on inner groups
    S = np.full((Gi, K), np.nan)
    sample_loss = np.full((len(inner_idx), K), np.nan) if collect_sample_losses else None
    for gi, gname in enumerate(inner_groups):
        te = np.where(gin == gname)[0]
        tr = np.where(gin != gname)[0]
        if len(te) == 0 or len(tr) == 0:
            continue
        preds = _fit_predict_group(candidates, task, seed, Xin[tr], yin[tr],
                                   [Xin[te]])
        for c in candidates:
            p = preds[c.cid][0]
            if p is None or len(p) == 0:
                continue
            S[gi, c.cid] = loss_fn(yin[te], p, task)
            if collect_sample_losses:
                sample_loss[te, c.cid] = per_sample_loss(yin[te], p, task)

    # ---- block-aware random K-fold CV on inner data (ignores groups:
    #      this is what is reported in most chemometric papers)
    cv_rand = np.full((n_rand_folds, K), np.nan)
    gkf = GroupKFold(n_splits=min(n_rand_folds, len(ublocks)))
    for fi, (tr, te) in enumerate(gkf.split(Xin, yin, groups=bin_)):
        if fi >= n_rand_folds:
            break
        preds = _fit_predict_group(candidates, task, seed, Xin[tr], yin[tr],
                                   [Xin[te]])
        for c in candidates:
            p = preds[c.cid][0]
            if p is not None and len(p):
                cv_rand[fi, c.cid] = loss_fn(yin[te], p, task)

    # ---- truths: train on all inner (and on inner-train for the
    #      in-distribution holdout), evaluate every candidate
    loss_out = np.full(K, np.nan)
    sample_loss_out = (np.full((len(out_idx), K), np.nan)
                       if collect_sample_losses else None)
    preds_full = _fit_predict_group(candidates, task, seed, Xin, yin, [Xout])
    for c in candidates:
        p = preds_full[c.cid][0]
        if p is not None and len(p):
            loss_out[c.cid] = loss_fn(yout, p, task)
            if collect_sample_losses:
                sample_loss_out[:, c.cid] = per_sample_loss(yout, p, task)

    loss_in = np.full(K, np.nan)
    if len(te_in) and len(tr_in):
        preds_in = _fit_predict_group(candidates, task, seed, Xin[tr_in],
                                      yin[tr_in], [Xin[te_in]])
        for c in candidates:
            p = preds_in[c.cid][0]
            if p is not None and len(p):
                loss_in[c.cid] = loss_fn(yin[te_in], p, task)

    return OuterResult(
        dataset=ds.key, held_out_group=str(held_out_group),
        n_inner=int(len(inner_idx)), n_out=int(len(out_idx)),
        candidate_labels=labels, S_logo=S,
        inner_group_names=[str(g) for g in inner_groups],
        cv_rand=cv_rand, loss_in=loss_in, loss_out=loss_out,
        sample_loss=sample_loss, sample_loss_out=sample_loss_out,
        fit_seconds=time.time() - t0,
        notes={"n_in_dist_holdout": int(len(te_in)),
               "n_inner_groups": int(Gi),
               "in_dist_holdout_blocks": int(n_hold)},
    )
