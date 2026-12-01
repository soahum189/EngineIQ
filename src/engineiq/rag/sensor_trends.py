"""Phase 8 support: measured sensor trends in the C-MAPSS training data.

The synthesized notes on HPC and fan degradation quote these numbers instead of
claims from memory. For every non-constant sensor of a subset (training split,
all engines) it reports:

- spearman_vs_rul: Spearman correlation between the sensor value and RUL_raw,
  pooled over all rows. Negative = the sensor rises as the engine nears failure.
- median_change: per engine, mean of the last 10 cycles minus mean of the first
  10 cycles; the median over engines (sensor units).
- frac_engines_rising: share of engines whose change is positive.

Outputs: results/phase8/sensor_trends.csv, and
results/phase8/sensor_change_by_engine.csv (the per-engine change for every
sensor; used to check whether all engines of a subset move the same way).
CLI: python -m engineiq.rag.sensor_trends
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from engineiq.config import load_settings
from engineiq.data.labeling import add_rul_raw
from engineiq.data.loader import load_cmapss
from engineiq.data.preprocess import find_flat_sensors
from engineiq.data.schema import SENSOR_COLS

EDGE = 10


def engine_changes(train: pd.DataFrame, sensors: list[str], edge: int = EDGE) -> pd.DataFrame:
    """Per engine: mean of the last `edge` cycles minus mean of the first `edge` cycles."""
    df = train.sort_values(["unit", "cycle"])
    g = df.groupby("unit")[sensors]
    return g.tail(edge).groupby(df["unit"]).mean() - g.head(edge).groupby(df["unit"]).mean()


def sensor_trends(train: pd.DataFrame, threshold: float, edge: int = EDGE) -> pd.DataFrame:
    df = add_rul_raw(train)
    flat = set(find_flat_sensors(df, threshold))
    rows = []
    for s in SENSOR_COLS:
        if s in flat:
            continue
        rho = df[s].rank().corr(df["RUL_raw"].rank())
        change = engine_changes(df, [s], edge)[s]
        rows.append({
            "sensor": s,
            "spearman_vs_rul": float(rho),
            "median_change": float(np.median(change)),
            "frac_engines_rising": float((change > 0).mean()),
            "n_engines": int(change.size),
        })
    return pd.DataFrame(rows)


def main() -> None:
    cfg = load_settings()
    out, per_engine = [], []
    for subset in cfg.data.subsets:
        train, _, _ = load_cmapss(subset, cfg.paths.raw)
        t = sensor_trends(train, cfg.data.flat_sensor_std_threshold)
        t.insert(0, "dataset", subset)
        out.append(t)
        e = engine_changes(train, list(t["sensor"])).reset_index()
        e.insert(0, "dataset", subset)
        per_engine.append(e)
    res = pd.concat(out, ignore_index=True)
    path = Path(cfg.paths.results) / "phase8" / "sensor_trends.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(path, index=False, float_format="%.4f")
    pd.concat(per_engine, ignore_index=True).to_csv(
        path.with_name("sensor_change_by_engine.csv"), index=False, float_format="%.4f")
    print(res.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
