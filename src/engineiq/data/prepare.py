"""One-call data preparation shared by every model (identical conditions)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.preprocessing import MinMaxScaler

from engineiq.config import Settings
from engineiq.data.labeling import add_rul
from engineiq.data.loader import load_cmapss
from engineiq.data.preprocess import apply_scaler, fit_scaler, save_scaler, select_features
from engineiq.data.splits import unit_split
from engineiq.data.windows import make_last_windows, make_windows


@dataclass
class Prepared:
    subset: str
    features: list[str]
    scaler: MinMaxScaler
    train_units: list[int]
    val_units: list[int]
    X_train: np.ndarray
    y_train: np.ndarray
    units_train: np.ndarray
    end_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    units_val: np.ndarray
    end_val: np.ndarray
    X_test: np.ndarray        # last window of each official test engine
    test_units: np.ndarray
    y_test_raw: np.ndarray    # official RUL file (primary target)
    y_test_capped: np.ndarray # same, capped (secondary)


def prepare_dataset(subset: str, cfg: Settings, save: bool = True) -> Prepared:
    """Load, label, split by engine, scale on train engines only, window."""
    train, test, rul = load_cmapss(subset, cfg.paths.raw)
    df = add_rul(train, cfg.data.rul_cap)
    feats = select_features(df, cfg.data.flat_sensor_std_threshold)

    tr_u, va_u = unit_split(df, cfg.data.val_fraction, cfg.seed)
    scaler = fit_scaler(df[df.unit.isin(tr_u)], feats)  # train engines only
    dfs = apply_scaler(df, scaler, feats)

    w = cfg.data.window
    Xtr, ytr, utr, etr = make_windows(dfs[dfs.unit.isin(tr_u)], feats, w)
    Xva, yva, uva, eva = make_windows(dfs[dfs.unit.isin(va_u)], feats, w)
    assert set(utr).isdisjoint(set(uva)), "window-level leakage"

    test_s = apply_scaler(test, scaler, feats)
    Xte, ute, _ = make_last_windows(test_s, feats, w)
    y_raw = rul["RUL"].to_numpy(dtype=np.float32)
    assert len(y_raw) == len(Xte), "test engines and RUL file length differ"

    if save:
        save_scaler(scaler, Path(cfg.paths.processed) / f"{subset}_scaler.joblib")
        out = Path(cfg.paths.results) / "phase3"
        out.mkdir(parents=True, exist_ok=True)
        manifest = {"subset": subset, "seed": cfg.seed,
                    "train_units": sorted(tr_u), "val_units": sorted(va_u),
                    "features": feats}
        (out / f"split_manifest_{subset}.json").write_text(json.dumps(manifest, indent=2))

    return Prepared(
        subset, feats, scaler, sorted(tr_u), sorted(va_u),
        Xtr, ytr, utr, etr, Xva, yva, uva, eva,
        Xte, ute, y_raw, np.minimum(y_raw, cfg.data.rul_cap),
    )