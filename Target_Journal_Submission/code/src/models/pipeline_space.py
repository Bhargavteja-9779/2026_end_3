"""The candidate pipeline space that an analyst screens.

A *candidate* is (spectral preprocessing) x (column scaling) x (predictor with
its hyper-parameters).  The grid below mirrors what is routinely screened in
chemometric practice; its size (order 10^2-10^3) is precisely what creates the
selection problem studied in this work.
"""
from __future__ import annotations

import inspect

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from sklearn.cross_decomposition import PLSRegression
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR
from sklearn.base import BaseEstimator, RegressorMixin

from ..preprocessing.chemometrics import make_preprocessor


class PLSRegressorWrapper(BaseEstimator, RegressorMixin):
    """PLS regression with 1-D output (the chemometric workhorse)."""

    def __init__(self, n_components: int = 5):
        self.n_components = n_components

    def fit(self, X, y):
        n_max = min(self.n_components, X.shape[1], max(1, X.shape[0] - 1))
        self._pls = PLSRegression(n_components=max(1, n_max), scale=False)
        self._pls.fit(X, np.asarray(y).reshape(-1, 1))
        return self

    def predict(self, X):
        return self._pls.predict(X).ravel()


class PCRRegressor(BaseEstimator, RegressorMixin):
    """Principal Component Regression."""

    def __init__(self, n_components: int = 10):
        self.n_components = n_components

    def fit(self, X, y):
        n_max = min(self.n_components, X.shape[1], max(1, X.shape[0] - 1))
        self._pca = PCA(n_components=max(1, n_max), random_state=0).fit(X)
        Z = self._pca.transform(X)
        self._lin = Ridge(alpha=1e-8).fit(Z, y)
        return self

    def predict(self, X):
        return self._lin.predict(self._pca.transform(X))


@dataclass(frozen=True)
class Candidate:
    cid: int
    preprocessing: str
    scaling: str
    model_family: str
    model_params: Dict[str, object]

    @property
    def label(self) -> str:
        pstr = ",".join(f"{k}={v}" for k, v in sorted(self.model_params.items()))
        return f"{self.preprocessing}|{self.scaling}|{self.model_family}({pstr})"

    def build(self, task: str, seed: int, n_jobs: int = 1) -> Pipeline:
        steps = [("prep", make_preprocessor(self.preprocessing))]
        if self.scaling == "autoscale":
            steps.append(("scale", StandardScaler()))
        elif self.scaling == "center":
            steps.append(("scale", StandardScaler(with_std=False)))
        steps.append(("model", _make_model(self.model_family, self.model_params,
                                           task, seed, n_jobs)))
        return Pipeline(steps)


_LOGREG_USES_ALPHA = "alpha" in inspect.signature(LogisticRegression).parameters


def _logistic(C: float, seed):
    """LogisticRegression with the penalty expressed for the installed version.

    scikit-learn 1.10 deprecated ``C`` in favour of ``alpha = 1 / C`` (removal
    in 1.14).  The two parameterisations are equivalent, so selecting on either
    gives identical models; this keeps the code working on both.
    """
    kw = dict(max_iter=400, tol=1e-3, random_state=seed)
    if _LOGREG_USES_ALPHA:
        return LogisticRegression(alpha=1.0 / C, **kw)
    return LogisticRegression(C=C, **kw)


def _make_model(fam: str, prm: Dict[str, object], task: str, seed: int,
                n_jobs: int):
    reg = task == "regression"
    if fam == "pls":
        return PLSRegressorWrapper(n_components=int(prm["n_components"]))
    if fam == "pcr":
        return PCRRegressor(n_components=int(prm["n_components"]))
    if fam == "ridge":
        return Ridge(alpha=float(prm["alpha"]), random_state=None)
    if fam == "logreg":
        return _logistic(float(prm["C"]), seed)
    if fam == "plsda":
        return Pipeline([
            ("pls", _PLSFeatures(int(prm["n_components"]))),
            ("lda", LinearDiscriminantAnalysis()),
        ])
    if fam == "svm":
        if reg:
            return SVR(C=float(prm["C"]), gamma=prm["gamma"], epsilon=0.05,
                       cache_size=500)
        return SVC(C=float(prm["C"]), gamma=prm["gamma"], cache_size=500,
                   random_state=seed)
    if fam == "knn":
        K = KNeighborsRegressor if reg else KNeighborsClassifier
        return K(n_neighbors=int(prm["k"]), weights=str(prm["weights"]))
    if fam == "rf":
        R = RandomForestRegressor if reg else RandomForestClassifier
        return R(n_estimators=int(prm["n_estimators"]),
                 max_features=prm["max_features"],
                 min_samples_leaf=int(prm["min_samples_leaf"]),
                 random_state=seed, n_jobs=n_jobs)
    if fam == "mlp":
        # A small feed-forward network, included so that the paper's scope can
        # be tested rather than only stated. It is the one model family here
        # that is not classical chemometrics, and it is deliberately modest:
        # a few hundred spectra per measurement group will not train anything
        # larger, and a network that cannot be fitted on the data at hand
        # would test nothing. early_stopping holds out a slice of the training
        # fold internally, which is inside the fold and so cannot leak.
        M = MLPRegressor if reg else MLPClassifier
        return M(hidden_layer_sizes=tuple(prm["hidden"]),
                 alpha=float(prm["alpha"]), activation="relu",
                 learning_rate_init=1e-3, max_iter=4000, early_stopping=True,
                 n_iter_no_change=20, validation_fraction=0.15,
                 random_state=seed)
        # max_iter is deliberately generous. At 400 every fit stopped on the
        # iteration limit rather than on the early-stopping criterion, which
        # would have made the variant a test of an under-trained network
        # instead of a test of the model family. With the limit raised, the
        # fits stop when the held-out slice of the training fold stops
        # improving, which is the intended behaviour.
    raise ValueError(f"unknown model family {fam}")


class _PLSFeatures(BaseEstimator):
    """PLS scores on dummy-coded classes, used as PLS-DA front end."""

    def __init__(self, n_components: int = 5):
        self.n_components = n_components

    def fit(self, X, y):
        classes = np.unique(y)
        Y = np.zeros((len(y), len(classes)))
        for j, c in enumerate(classes):
            Y[y == c, j] = 1.0
        n_max = min(self.n_components, X.shape[1], max(1, X.shape[0] - 1))
        self._pls = PLSRegression(n_components=max(1, n_max), scale=False)
        self._pls.fit(X, Y)
        return self

    def transform(self, X):
        return self._pls.transform(X)

    def fit_transform(self, X, y=None, **kw):
        return self.fit(X, y).transform(X)


def build_candidates(task: str, grid: str = "full",
                     preprocessings: Optional[List[str]] = None) -> List[Candidate]:
    """Construct the candidate list for a task.

    ``grid='full'`` is the realistic screening grid; ``grid='quick'`` is a
    reduced grid used for pipeline verification only. ``grid='quick_nn'`` is
    the reduced grid with a small neural network family added, used by one
    robustness variant to test whether the paper's conclusions are confined to
    classical chemometric model classes.
    """
    if preprocessings is None:
        preprocessings = (["raw", "snv", "msc", "sg_d1", "sg_d2", "snv_sg_d1",
                           "detrend", "snv_detrend"] if grid == "full"
                          else ["raw", "snv", "sg_d1"])
    scalings = ["center", "autoscale"] if grid == "full" else ["center"]

    model_specs: List[tuple] = []
    if task == "regression":
        ncs = [2, 4, 6, 8, 10, 14, 20] if grid == "full" else [4, 10]
        model_specs += [("pls", {"n_components": n}) for n in ncs]
        if grid == "full":
            model_specs += [("pcr", {"n_components": n}) for n in [5, 10, 20]]
            model_specs += [("ridge", {"alpha": a}) for a in [1e-3, 1e-1, 1e1, 1e3]]
            model_specs += [("svm", {"C": c, "gamma": "scale"})
                            for c in [1.0, 100.0]]
            model_specs += [("knn", {"k": k, "weights": "distance"}) for k in [3, 10]]
            model_specs += [("rf", {"n_estimators": 100, "max_features": "sqrt",
                                    "min_samples_leaf": msl})
                            for msl in [1, 5]]
        else:
            model_specs += [("ridge", {"alpha": 1.0})]
    else:
        ncs = [2, 4, 6, 10, 14, 20] if grid == "full" else [4, 10]
        model_specs += [("plsda", {"n_components": n}) for n in ncs]
        if grid == "full":
            model_specs += [("logreg", {"C": c}) for c in [1e-2, 1.0]]
            model_specs += [("svm", {"C": c, "gamma": "scale"})
                            for c in [1.0, 100.0]]
            model_specs += [("knn", {"k": k, "weights": "distance"})
                            for k in [1, 5, 15]]
            model_specs += [("rf", {"n_estimators": 100, "max_features": "sqrt",
                                    "min_samples_leaf": msl})
                            for msl in [1, 5]]
        else:
            model_specs += [("logreg", {"C": 1.0})]

    if grid == "quick_nn":
        # three network shapes, so the family is represented by more than one
        # point in the grid and a reader can see whether the result depends on
        # which network was tried
        model_specs += [("mlp", {"hidden": h, "alpha": a})
                        for h, a in [((64,), 1e-3), ((128, 64), 1e-3),
                                     ((128, 64), 1e-1)]]

    out: List[Candidate] = []
    cid = 0
    for p in preprocessings:
        for s in scalings:
            for fam, prm in model_specs:
                out.append(Candidate(cid, p, s, fam, dict(prm)))
                cid += 1
    return out
