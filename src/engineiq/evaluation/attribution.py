"""Phase 7 attribution: global permutation importance and local occlusion."""
from __future__ import annotations

from typing import Callable

import numpy as np

Predictor = Callable[[np.ndarray], np.ndarray]  # (N, window, F) -> (N,) cycles


def _rmse(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


def permutation_importance(
    predict: Predictor, X: np.ndarray, y: np.ndarray, repeats: int = 10, seed: int = 42
) -> tuple[float, np.ndarray, np.ndarray]:
    """Global importance = RMSE increase when one feature is shuffled across windows.

    The whole 30-step trace of a feature is moved between windows together, so each
    window keeps a physically coherent trace. The same permutations are reused for
    every feature and every model, which keeps comparisons fair.
    Returns (baseline_rmse, mean_increase[F], std_increase[F]).
    """
    n, _, f = X.shape
    rng = np.random.default_rng(seed)
    perms = [rng.permutation(n) for _ in range(repeats)]
    base = _rmse(y, predict(X))
    inc = np.zeros((f, repeats))
    Xp = X.copy()
    for j in range(f):
        for r, perm in enumerate(perms):
            Xp[:, :, j] = X[perm, :, j]
            inc[j, r] = _rmse(y, predict(Xp)) - base
        Xp[:, :, j] = X[:, :, j]  # restore before the next feature
    return base, inc.mean(axis=1), inc.std(axis=1)


def occlusion(
    predict: Predictor,
    window: np.ndarray,
    train_mean: np.ndarray,
    feature_names: list[str],
    top_k: int = 3,
) -> tuple[float, np.ndarray, list[tuple[str, float]]]:
    """Local attribution for one window (window, F).

    Each feature's 30-step trace is replaced by its training mean (scaled space).
    delta = prediction_with_feature_removed - original_prediction, in cycles.
    delta < 0 means the feature was pushing the prediction UP; delta > 0 means DOWN.
    Returns (original_prediction, delta[F], top_k as [(feature, delta)] by |delta|).
    """
    f = window.shape[1]
    base = float(predict(window[None])[0])
    batch = np.repeat(window[None], f, axis=0)
    for j in range(f):
        batch[j, :, j] = train_mean[j]
    delta = np.asarray(predict(batch)) - base
    order = np.argsort(-np.abs(delta))[:top_k]
    return base, delta, [(feature_names[j], float(delta[j])) for j in order]