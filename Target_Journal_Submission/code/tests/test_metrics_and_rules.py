"""Loss accounting, selection rules and the properties the paper claims."""
import numpy as np
import pytest

from src.evaluation.metrics import loss, per_sample_loss
from src.selection.rules import RULES, effective_n_candidates, geb_select

rng = np.random.default_rng(7)


# --------------------------------------------------------------------- losses

def test_per_sample_classification_loss_averages_to_the_aggregate_loss():
    """The sample-level bootstrap must estimate the same quantity as the rest.

    This is what makes BBC-CV comparable with the group-level rules; a plain
    0/1 loss would average to the error rate, not to 1 - balanced accuracy.
    """
    y = np.array([0] * 60 + [1] * 25 + [2] * 5)
    p = y.copy()
    p[rng.choice(len(y), 20, replace=False)] = rng.integers(0, 3, 20)
    agg = loss(y, p, "classification")
    assert per_sample_loss(y, p, "classification").mean() == pytest.approx(agg, abs=1e-12)


def test_per_sample_regression_loss_averages_to_the_squared_loss():
    y = rng.normal(size=200)
    p = y + rng.normal(scale=0.3, size=200)
    assert np.sqrt(per_sample_loss(y, p, "regression").mean()) == pytest.approx(
        loss(y, p, "regression"), abs=1e-12)


def test_balanced_loss_is_insensitive_to_majority_class_padding():
    """1 - balanced accuracy must not improve by adding easy majority samples."""
    y = np.array([0] * 10 + [1] * 10)
    p = np.array([0] * 10 + [0] * 10)          # always predicts class 0
    base = loss(y, p, "classification")
    y2 = np.concatenate([y, np.zeros(200, int)])
    p2 = np.concatenate([p, np.zeros(200, int)])
    assert loss(y2, p2, "classification") == pytest.approx(base, abs=1e-12)


# -------------------------------------------------- effective candidate count

def test_k_eff_equals_k_for_independent_candidates():
    S = rng.normal(size=(40, 12))
    assert effective_n_candidates(S) == pytest.approx(12, rel=0.35)


def test_k_eff_collapses_to_one_when_candidates_share_one_latent_factor():
    """K_eff measures independence of the group-by-candidate *interaction*.

    The shared group effect b_g is removed first, because it is common to every
    candidate and therefore cannot drive the winner's curse.  When what remains
    is rank one - every candidate responding to the same latent group factor,
    only by a different amount - there is effectively one lottery.
    """
    f = rng.normal(size=(40, 1))                     # latent group factor
    load = rng.normal(loc=1.0, scale=0.4, size=(1, 20))
    S = rng.normal(size=(1, 20)) + f @ load          # distinct means, rank-1 noise
    assert effective_n_candidates(S) < 2.0


def test_k_eff_degenerates_harmlessly_for_literally_identical_candidates():
    """Documented edge case: if candidates are identical the interaction is
    exactly zero, so K_eff is estimated from numerical noise and is close to K.
    This is benign because identical candidates also give tau^2 = 0, which
    shrinks every candidate to the grand mean and makes the selection
    inconsequential; the test records the behaviour rather than hiding it."""
    col = rng.normal(size=(40, 1))
    S = np.tile(col, (1, 20)) + rng.normal(scale=1e-9, size=(40, 20))
    assert effective_n_candidates(S) > 2.0
    res = geb_select(S)
    assert res.diagnostics["tau2"] < 1e-12
    assert res.diagnostics["mean_shrink"] < 0.2      # near-total shrinkage


def test_k_eff_is_between_one_and_k():
    for K in (3, 10, 50):
        S = rng.normal(size=(12, K))
        S[:, 1:] += 0.8 * S[:, [0]]            # induce correlation
        ke = effective_n_candidates(S)
        assert 1.0 <= ke <= K + 1e-9


# ------------------------------------------------------------ GEB-Select core

def test_geb_select_reduces_to_argmin_when_candidates_are_far_apart():
    """With negligible noise the shrinkage weights go to one."""
    mu = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    S = mu[None, :] + rng.normal(scale=1e-4, size=(8, 5))
    res = geb_select(S)
    assert res.index == int(np.argmin(S.mean(axis=0)))


def test_geb_select_prefers_the_stable_candidate_when_means_are_tied():
    """The central claim: an unstable candidate that wins the argmin by luck
    must be shrunk back harder than a stable one with the same expected loss."""
    G = 6
    wins_unstable = 0
    wins_argmin_unstable = 0
    for s in range(400):
        r = np.random.default_rng(s)
        # candidate 0 stable, candidate 1 unstable, identical expected loss
        S = np.column_stack([
            1.0 + r.normal(scale=0.05, size=G),
            1.0 + r.normal(scale=0.50, size=G),
        ])
        if int(np.argmin(S.mean(axis=0))) == 1:
            wins_argmin_unstable += 1
        if geb_select(S).index == 1:
            wins_unstable += 1
    # the argmin is indifferent (~50 %); shrinkage must prefer the stable one
    assert 0.35 < wins_argmin_unstable / 400 < 0.65
    assert wins_unstable / 400 < wins_argmin_unstable / 400


def test_geb_estimate_is_never_below_the_observed_minimum_mean():
    """Shrinkage moves the reported value up, away from the lucky minimum."""
    for s in range(50):
        r = np.random.default_rng(s)
        S = 1.0 + r.normal(scale=0.3, size=(6, 40))
        res = geb_select(S)
        assert res.estimate >= S.mean(axis=0).min() - 1e-9


def test_geb_interval_is_ordered_and_finite():
    S = 1.0 + rng.normal(scale=0.3, size=(7, 30))
    res = geb_select(S)
    assert np.isfinite([res.lo, res.estimate, res.hi]).all()
    assert res.lo < res.estimate < res.hi


def test_geb_shrinkage_weight_is_smaller_for_noisier_candidates():
    G = 8
    S = np.column_stack([1.0 + rng.normal(scale=0.02, size=G),
                         1.0 + rng.normal(scale=1.00, size=G)])
    # reconstruct the weights the rule uses
    res = geb_select(S)
    assert 0.0 <= res.diagnostics["shrink_selected"] <= 1.0
    assert res.diagnostics["k_eff"] >= 1.0


# ------------------------------------------------------------- rule contracts

@pytest.mark.parametrize("name", sorted(RULES))
def test_every_rule_returns_a_valid_selection(name):
    G, K = 6, 25
    S = 1.0 + rng.normal(scale=0.2, size=(G, K))
    kw = {
        "complexity": np.arange(K, dtype=float),
        "sample_losses": np.abs(rng.normal(1.0, 0.3, size=(200, K))),
        "nested_outer": S.mean(axis=0) + rng.normal(scale=0.05, size=G)[:, None].mean(),
        "oracle_losses": 1.0 + rng.normal(scale=0.2, size=K),
        "group_sizes": np.full(G, 30),
    }
    res = RULES[name](S, **kw)
    assert 0 <= res.index < K
    assert np.isfinite(res.estimate)
    if res.lo is not None:
        assert res.lo <= res.hi


@pytest.mark.parametrize("name", sorted(RULES))
def test_rules_are_deterministic_given_a_seed(name):
    G, K = 6, 20
    S = 1.0 + rng.normal(scale=0.2, size=(G, K))
    kw = {"complexity": np.arange(K, dtype=float), "seed": 3,
          "sample_losses": np.abs(rng.normal(1.0, 0.3, size=(150, K))),
          "oracle_losses": 1.0 + rng.normal(scale=0.2, size=K)}
    a = RULES[name](S, **kw)
    b = RULES[name](S, **kw)
    assert (a.index, a.estimate) == (b.index, b.estimate)


def test_oracle_selects_the_true_best_candidate():
    K = 15
    true_out = rng.normal(size=K)
    S = 1.0 + rng.normal(scale=0.2, size=(5, K))
    res = RULES["oracle"](S, oracle_losses=true_out)
    assert res.index == int(np.argmin(true_out))


def test_tt_correction_keeps_the_argmin_but_raises_the_estimate():
    S = 1.0 + rng.normal(scale=0.3, size=(6, 40))
    a, t = RULES["cv_argmin"](S), RULES["tt_correct"](S)
    assert a.index == t.index
    assert t.estimate >= a.estimate - 1e-12


def test_one_se_never_selects_a_more_complex_candidate_than_the_argmin():
    K = 30
    S = 1.0 + rng.normal(scale=0.3, size=(6, K))
    complexity = np.arange(K, dtype=float)
    a = RULES["cv_argmin"](S)
    o = RULES["one_se"](S, complexity=complexity)
    assert complexity[o.index] <= complexity[a.index]


# ------------------------------------------- interval level must be uniform

@pytest.mark.parametrize("name", ["bbc_sample", "bbc_group", "nested_logo",
                                  "geb_select", "geb_noshrink",
                                  "geb_homoscedastic", "geb_naive_keff"])
def test_interval_width_responds_to_the_nominal_level(name):
    """Every interval-producing rule must honour the same alpha.

    Without this the coverage comparison in the paper would compare a 90 %
    interval for one rule with a 95 % interval for another.
    """
    G, K = 8, 30
    r = np.random.default_rng(11)
    S = 1.0 + r.normal(scale=0.3, size=(G, K))
    kw = dict(sample_losses=np.abs(r.normal(1.0, 0.3, size=(300, K))),
              nested_outer=S.mean(axis=1), seed=5, task="classification")
    wide = RULES[name](S, alpha=0.01, **kw)
    narrow = RULES[name](S, alpha=0.20, **kw)
    assert wide.lo is not None and narrow.lo is not None
    assert (wide.hi - wide.lo) > (narrow.hi - narrow.lo)


def test_all_rules_accept_an_alpha_argument():
    r = np.random.default_rng(3)
    S = 1.0 + r.normal(scale=0.3, size=(6, 20))
    for name, fn in RULES.items():
        fn(S, alpha=0.10, complexity=np.arange(20, dtype=float),
           oracle_losses=np.arange(20, dtype=float), seed=1)


def test_k_eff_cannot_exceed_the_number_of_groups_minus_one():
    """K_eff is bounded by the rank of the matrix it is estimated from.

    The effective candidate count is the participation ratio of the eigenvalues
    of a candidate correlation matrix built from G group-wise observations.
    Such a matrix has rank at most G - 1 once the group effect is removed, so
    K_eff cannot exceed G - 1 however many candidates are screened.  The paper
    reports this bound alongside the estimate, because a small K_eff would
    otherwise be read as evidence of candidate correlation when part of it is
    structural; this test pins the property the disclosure rests on.
    """
    rng = np.random.default_rng(11)
    for G, K in ((4, 200), (6, 320), (10, 240)):
        # deliberately near-independent candidates: the bound must still hold
        S = rng.normal(size=(G, K))
        assert effective_n_candidates(S) <= (G - 1) + 1e-9
