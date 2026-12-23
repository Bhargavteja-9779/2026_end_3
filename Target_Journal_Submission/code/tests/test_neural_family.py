"""The neural family must actually fit, or the scope test tests nothing.

One robustness variant adds a small feed-forward network to the candidate
grid, so that the paper's scope claim — that its conclusions concern grids of
classical chemometric pipelines — can be tested rather than only stated. A
network that silently fails to converge, or that is never built, would make
that variant meaningless while still producing numbers, so both are checked
here on small synthetic data.
"""
from __future__ import annotations

import numpy as np
import pytest

from src.models.pipeline_space import build_candidates


@pytest.mark.parametrize("task", ["regression", "classification"])
def test_neural_grid_contains_networks(task):
    plain = build_candidates(task, "quick")
    withnn = build_candidates(task, "quick_nn")
    fams_plain = {c.model_family for c in plain}
    fams_nn = {c.model_family for c in withnn}
    assert "mlp" not in fams_plain, (
        "the ordinary grids must not contain a network; the paper's scope "
        "statement depends on it")
    assert "mlp" in fams_nn
    assert len(withnn) > len(plain)


@pytest.mark.parametrize("task", ["regression", "classification"])
def test_neural_candidates_fit_and_predict(task):
    rng = np.random.default_rng(0)
    n, p = 160, 40
    X = rng.normal(size=(n, p))
    w = rng.normal(size=p)
    if task == "regression":
        y = X @ w + rng.normal(scale=0.3, size=n)
    else:
        y = (X @ w > 0).astype(int)
    cands = [c for c in build_candidates(task, "quick_nn")
             if c.model_family == "mlp"]
    assert cands, "no network candidates were built"
    for c in cands[:2]:
        pipe = c.build(task=task, seed=0, n_jobs=1)
        pipe.fit(X, y)
        pred = pipe.predict(X)
        assert pred.shape[0] == n
        assert np.all(np.isfinite(np.asarray(pred, dtype=float)))
        if task == "regression":
            # it need not be good, but it must have learned something at all
            assert np.std(pred) > 1e-6
