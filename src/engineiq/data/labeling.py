"""RUL labels. Raw and capped are separate explicit steps."""
from __future__ import annotations

import pandas as pd


def add_rul_raw(df: pd.DataFrame) -> pd.DataFrame:
    """RUL_raw = max_cycle(unit) - cycle."""
    out = df.copy()
    out["RUL_raw"] = out.groupby("unit")["cycle"].transform("max") - out["cycle"]
    return out


def apply_cap(df: pd.DataFrame, cap: int) -> pd.DataFrame:
    """RUL = min(RUL_raw, cap)."""
    out = df.copy()
    out["RUL"] = out["RUL_raw"].clip(upper=cap)
    return out


def add_rul(df: pd.DataFrame, cap: int) -> pd.DataFrame:
    """Add both RUL_raw and capped RUL columns."""
    return apply_cap(add_rul_raw(df), cap)