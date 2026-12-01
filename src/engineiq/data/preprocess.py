"""Flat-sensor detection and train-only MinMax scaling."""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from engineiq.data.schema import OP_COLS, SENSOR_COLS


def find_flat_sensors(df: pd.DataFrame, threshold: float) -> list[str]:
    """Sensors whose std across the frame is below the threshold."""
    return [s for s in SENSOR_COLS if df[s].std() < threshold]


def select_features(df: pd.DataFrame, threshold: float) -> list[str]:
    """3 operating settings + all non-flat sensors."""
    flat = set(find_flat_sensors(df, threshold))
    return OP_COLS + [s for s in SENSOR_COLS if s not in flat]


def fit_scaler(train_df: pd.DataFrame, feature_cols: list[str]) -> MinMaxScaler:
    """Fit on the given frame only. Caller must pass training units only."""
    scaler = MinMaxScaler()
    scaler.fit(train_df[feature_cols])
    return scaler


def apply_scaler(df: pd.DataFrame, scaler: MinMaxScaler, feature_cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    out[feature_cols] = scaler.transform(df[feature_cols])
    return out


def save_scaler(scaler: MinMaxScaler, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, path)