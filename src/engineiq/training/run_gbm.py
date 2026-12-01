"""Train LightGBM (point + quantile heads) for one (dataset, seed).

Usage:
  python -m engineiq.training.run_gbm --dataset FD001 --seed 42
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import joblib
import lightgbm
import numpy as np
import pandas as pd
import sklearn

from engineiq.config import load_settings
from engineiq.data.loader import sha256
from engineiq.data.prepare import prepare_dataset
from engineiq.models.gbm import engineer_features, fit_lightgbm
from engineiq.seeding import set_all_seeds
from engineiq.training.run_experiment import _git_sha


def run(dataset: str, seed: int, force: bool = False) -> None:
    cfg = load_settings()
    out_dir = Path(cfg.paths.models) / dataset / "lightgbm" / str(seed)
    meta_path = out_dir / "metadata.json"
    if meta_path.exists() and not force:
        print(f"SKIP (already trained): {out_dir}")
        return

    prep = prepare_dataset(dataset, cfg)
    set_all_seeds(seed)
    t0 = time.time()
    F_tr = engineer_features(prep.X_train)
    F_va = engineer_features(prep.X_val)
    F_te = engineer_features(prep.X_test)

    models = fit_lightgbm(
        F_tr, prep.y_train, F_va, prep.y_val,
        cfg.models["lightgbm"], cfg.uncertainty["levels"], seed,
    )
    secs = time.time() - t0

    val_pred = models["point"].predict(F_va)
    test_pred = models["point"].predict(F_te)
    val_rmse = float(np.sqrt(np.mean((val_pred - prep.y_val) ** 2)))
    test_rmse = float(np.sqrt(np.mean((test_pred - prep.y_test_raw) ** 2)))
    pred_std = float(val_pred.std())

    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, out_dir / "model.joblib")
    meta = {
        "dataset": dataset, "model": "lightgbm", "seed": seed,
        "git_sha": _git_sha(),
        "config_hash": hashlib.sha256(
            json.dumps(cfg.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()[:16],
        "data_checksum": sha256(Path(cfg.paths.raw) / f"train_{dataset}.txt"),
        "n_features": len(prep.features), "features": prep.features,
        "n_engineered_features": int(F_tr.shape[1]),
        "best_iteration_point": int(models["point"].best_iteration_ or 0),
        "quantile_alphas": sorted(models["quantiles"].keys()),
        "val_pred_std_cycles": pred_std,
        "train_seconds": secs,
        "library_versions": {
            "python": sys.version.split()[0], "lightgbm": lightgbm.__version__,
            "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__,
        },
        "sanity_check_only": {"val_rmse_capped": val_rmse, "test_rmse_vs_raw_rul": test_rmse},
    }
    meta_path.write_text(json.dumps(meta, indent=2))
    print("DONE", json.dumps(meta["sanity_check_only"] | {
        "val_pred_std_cycles": pred_std, "train_seconds": round(secs, 1),
        "best_iteration_point": meta["best_iteration_point"]}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["FD001", "FD003"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    run(a.dataset, a.seed, a.force)