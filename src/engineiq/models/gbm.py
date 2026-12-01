"""LightGBM on engineered window features, plus quantile heads."""
from __future__ import annotations

from typing import Any

import lightgbm as lgb
import numpy as np


def engineer_features(X: np.ndarray) -> np.ndarray:
    """(N, W, F) windows -> (N, 7*F) features, fully vectorized.
    Per feature: mean, std, min, max, slope, last value, first-minus-last delta."""
    n, w, f = X.shape
    t = np.arange(w, dtype=np.float32) - (w - 1) / 2.0
    slope = np.einsum("w,nwf->nf", t, X) / float((t**2).sum())
    feats = [
        X.mean(axis=1), X.std(axis=1), X.min(axis=1), X.max(axis=1),
        slope, X[:, -1, :], X[:, 0, :] - X[:, -1, :],
    ]
    return np.concatenate(feats, axis=1).astype(np.float32)


def feature_names(sensor_names: list[str]) -> list[str]:
    stats = ["mean", "std", "min", "max", "slope", "last", "delta"]
    return [f"{s}__{n}" for s in stats for n in sensor_names]


def quantile_alphas(levels: list[float]) -> list[float]:
    """All quantiles needed for the central intervals, plus the median."""
    alphas = {0.5}
    for lv in levels:
        alphas.add(round((1 - lv) / 2, 4))
        alphas.add(round(1 - (1 - lv) / 2, 4))
    return sorted(alphas)


def _make(cfg: dict[str, Any], seed: int, **extra: Any) -> lgb.LGBMRegressor:
    return lgb.LGBMRegressor(
        n_estimators=cfg["n_estimators"],
        learning_rate=cfg["lr"],
        max_depth=cfg["max_depth"],
        random_state=seed,
        deterministic=True,
        force_row_wise=True,
        verbose=-1,
        **extra,
    )


def fit_lightgbm(
    F_train: np.ndarray,
    y_train: np.ndarray,
    F_val: np.ndarray,
    y_val: np.ndarray,
    cfg: dict[str, Any],
    levels: list[float],
    seed: int,
) -> dict[str, Any]:
    """Train the point model and one model per quantile. Early stopping on validation."""
    stop = [lgb.early_stopping(cfg["early_stopping"], verbose=False)]

    point = _make(cfg, seed)
    point.fit(F_train, y_train, eval_X=F_val, eval_y=y_val, callbacks=stop)

    quantiles: dict[float, lgb.LGBMRegressor] = {}
    for a in quantile_alphas(levels):
        m = _make(cfg, seed, objective="quantile", alpha=a, boost_from_average=False)
        m.fit(F_train, y_train, eval_X=F_val, eval_y=y_val, callbacks=stop)
        quantiles[a] = m
    return {"point": point, "quantiles": quantiles}
