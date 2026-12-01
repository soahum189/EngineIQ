"""Engine-unit level splits (never by row)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def unit_split(df: pd.DataFrame, val_fraction: float, seed: int) -> tuple[set[int], set[int]]:
    """Split unit ids into disjoint (train_units, val_units)."""
    units = np.array(sorted(df["unit"].unique()))
    rng = np.random.RandomState(seed)
    rng.shuffle(units)
    n_val = int(round(len(units) * val_fraction))
    val_units = {int(u) for u in units[:n_val]}
    train_units = {int(u) for u in units[n_val:]}
    assert train_units.isdisjoint(val_units), "train/val unit leakage"
    return train_units, val_units