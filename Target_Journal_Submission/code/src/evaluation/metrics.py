"""Loss functions and performance metrics (all oriented lower-is-better)."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (balanced_accuracy_score, f1_score,
                             mean_squared_error, r2_score)

__all__ = ["loss", "full_metrics", "LOSS_NAME"]

LOSS_NAME = {"regression": "RMSE", "classification": "1 - balanced accuracy"}


def loss(y_true, y_pred, task: str) -> float:
    """Primary loss used for selection and evaluation (lower is better)."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    if task == "regression":
        return float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return float(1.0 - balanced_accuracy_score(y_true, y_pred))


def per_sample_loss(y_true, y_pred, task: str) -> np.ndarray:
    """Per-sample loss contributions, scaled so that their **mean reproduces
    the aggregate loss** used everywhere else.

    * regression: squared error, whose mean is MSE (RMSE after a square root).
    * classification: the class-balanced 0/1 loss
      ``n / (C * n_c) * 1[y != yhat]``, whose mean over the fold equals
      ``1 - balanced accuracy`` exactly.  Without this weighting a sample-level
      bootstrap would estimate the plain error rate and would not be comparable
      with the other rules.
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    if task == "regression":
        return (y_true - y_pred) ** 2
    err = (y_true != y_pred).astype(float)
    classes, counts = np.unique(y_true, return_counts=True)
    n, C = len(y_true), len(classes)
    cmap = {c: cnt for c, cnt in zip(classes, counts)}
    w = np.array([n / (C * cmap[c]) for c in y_true], dtype=float)
    return w * err


def full_metrics(y_true, y_pred, task: str) -> dict:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    if task == "regression":
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        sd = float(np.std(y_true, ddof=1)) if len(y_true) > 1 else float("nan")
        return {
            "rmse": rmse,
            "r2": float(r2_score(y_true, y_pred)) if len(y_true) > 1 else float("nan"),
            "mae": float(np.mean(np.abs(y_true - y_pred))),
            "bias": float(np.mean(y_pred - y_true)),
            "rpd": float(sd / rmse) if rmse > 0 else float("inf"),
        }
    return {
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "accuracy": float(np.mean(y_true == y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted")),
    }
