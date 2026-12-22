"""Chemometric spectral preprocessing transforms as scikit-learn transformers.

All transforms are row-wise (per-spectrum) except MSC, which requires a
reference spectrum estimated on the training data only.  Keeping the reference
inside ``fit`` is what prevents the preprocessing leakage documented for
chemometric pipelines (whole-dataset preprocessing before splitting).
"""
from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter
from sklearn.base import BaseEstimator, TransformerMixin

__all__ = [
    "Identity", "SNV", "MSC", "SavGol", "Detrend", "FirstDerivative",
    "make_preprocessor", "PREPROCESSOR_NAMES",
]

_EPS = 1e-12


class Identity(BaseEstimator, TransformerMixin):
    """No spectral preprocessing (raw absorbance/reflectance/intensity)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.asarray(X, dtype=np.float64)


class SNV(BaseEstimator, TransformerMixin):
    """Standard Normal Variate: per-spectrum centring and scaling."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        mu = X.mean(axis=1, keepdims=True)
        sd = X.std(axis=1, keepdims=True)
        return (X - mu) / np.maximum(sd, _EPS)


class MSC(BaseEstimator, TransformerMixin):
    """Multiplicative Scatter Correction against the training mean spectrum."""

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=np.float64)
        self.reference_ = X.mean(axis=0)
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        ref = self.reference_
        ref_c = ref - ref.mean()
        denom = max(float(ref_c @ ref_c), _EPS)
        row_mu = X.mean(axis=1, keepdims=True)
        slope = ((X - row_mu) @ ref_c)[:, None] / denom
        slope = np.where(np.abs(slope) < _EPS, _EPS, slope)
        intercept = row_mu - slope * ref.mean()
        return (X - intercept) / slope


class SavGol(BaseEstimator, TransformerMixin):
    """Savitzky-Golay smoothing / derivative filter along the spectral axis."""

    def __init__(self, window_length: int = 11, polyorder: int = 2, deriv: int = 0):
        self.window_length = window_length
        self.polyorder = polyorder
        self.deriv = deriv

    def fit(self, X, y=None):
        n_feat = np.asarray(X).shape[1]
        wl = int(self.window_length)
        if wl % 2 == 0:
            wl += 1
        wl = min(wl, n_feat if n_feat % 2 == 1 else n_feat - 1)
        wl = max(wl, self.polyorder + 1 + ((self.polyorder + 1) % 2 == 0))
        self.window_length_ = int(wl)
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        if self.window_length_ <= self.polyorder:
            return X
        return savgol_filter(
            X, window_length=self.window_length_, polyorder=self.polyorder,
            deriv=self.deriv, axis=1, mode="interp",
        )


class Detrend(BaseEstimator, TransformerMixin):
    """Remove a per-spectrum polynomial baseline in the spectral index."""

    def __init__(self, order: int = 2):
        self.order = order

    def fit(self, X, y=None):
        n_feat = np.asarray(X).shape[1]
        t = np.linspace(-1.0, 1.0, n_feat)
        V = np.vander(t, self.order + 1)
        self.pinv_ = np.linalg.pinv(V)
        self.V_ = V
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        coef = X @ self.pinv_.T
        return X - coef @ self.V_.T


class FirstDerivative(BaseEstimator, TransformerMixin):
    """Plain finite-difference derivative (no smoothing)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        return np.diff(X, axis=1, prepend=X[:, :1])


# Realistic chemometric preprocessing menu.  These are the options an analyst
# actually screens; the grid size is what creates the selection problem.
PREPROCESSOR_NAMES = [
    "raw", "snv", "msc", "sg_smooth", "sg_d1", "sg_d2",
    "snv_sg_d1", "msc_sg_d1", "detrend", "snv_detrend", "d1",
]


def make_preprocessor(name: str):
    """Return a fresh transformer (or Pipeline) for a preprocessing name."""
    from sklearn.pipeline import Pipeline

    if name == "raw":
        return Identity()
    if name == "snv":
        return SNV()
    if name == "msc":
        return MSC()
    if name == "sg_smooth":
        return SavGol(window_length=11, polyorder=2, deriv=0)
    if name == "sg_d1":
        return SavGol(window_length=11, polyorder=2, deriv=1)
    if name == "sg_d2":
        return SavGol(window_length=15, polyorder=2, deriv=2)
    if name == "snv_sg_d1":
        return Pipeline([("snv", SNV()), ("sg", SavGol(11, 2, 1))])
    if name == "msc_sg_d1":
        return Pipeline([("msc", MSC()), ("sg", SavGol(11, 2, 1))])
    if name == "detrend":
        return Detrend(order=2)
    if name == "snv_detrend":
        return Pipeline([("snv", SNV()), ("dt", Detrend(order=2))])
    if name == "d1":
        return FirstDerivative()
    raise ValueError(f"unknown preprocessor: {name}")
