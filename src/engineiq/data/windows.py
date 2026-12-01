"""Sliding-window construction."""
from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view


def make_windows(
    df: pd.DataFrame, feature_cols: list[str], window: int, target_col: str = "RUL"
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Full-length windows only. Returns X (N, W, F), y, unit_ids, end_cycles."""
    xs, ys, us, es = [], [], [], []
    for unit, g in df.groupby("unit"):
        g = g.sort_values("cycle")
        if len(g) < window:
            continue
        feats = g[feature_cols].to_numpy(dtype=np.float32)
        w = sliding_window_view(feats, (window, feats.shape[1]))[:, 0]
        xs.append(w)
        ys.append(g[target_col].to_numpy(dtype=np.float32)[window - 1 :])
        us.append(np.full(len(w), unit, dtype=np.int64))
        es.append(g["cycle"].to_numpy()[window - 1 :])
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(us), np.concatenate(es)


def make_last_windows(
    test_df: pd.DataFrame, feature_cols: list[str], window: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Last window per test engine. Engines shorter than `window` are
    left-padded by repeating their first row. Returns X, unit_ids, end_cycles."""
    xs, us, es = [], [], []
    for unit, g in test_df.groupby("unit"):
        g = g.sort_values("cycle")
        feats = g[feature_cols].to_numpy(dtype=np.float32)
        if len(feats) < window:
            pad = np.repeat(feats[:1], window - len(feats), axis=0)
            feats = np.concatenate([pad, feats])
        xs.append(feats[-window:])
        us.append(int(unit))
        es.append(int(g["cycle"].max()))
    return np.stack(xs), np.array(us), np.array(es)