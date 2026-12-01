"""Regression metrics, including the standard NASA asymmetric score."""
from __future__ import annotations

import numpy as np


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(y_pred) - np.asarray(y_true)) ** 2)))


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(y_pred) - np.asarray(y_true))))


def nasa_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Standard NASA score. d = pred - true.
    Early (d < 0): exp(-d/13) - 1.  Late (d >= 0): exp(d/10) - 1."""
    d = np.asarray(y_pred, dtype=float) - np.asarray(y_true, dtype=float)
    s = np.where(d < 0, np.exp(-d / 13.0) - 1.0, np.exp(d / 10.0) - 1.0)
    return float(np.sum(s))


def bucketed_rmse(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """RMSE inside true-RUL buckets: 0-30, 30-100, 100-125."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    out: dict[str, float] = {}
    for name, lo, hi in [("0-30", 0, 30), ("30-100", 30, 100), ("100-125", 100, float("inf"))]:
        m = (y_true >= lo) & (y_true < hi)
        out[name] = rmse(y_true[m], y_pred[m]) if m.any() else float("nan")
    return out
