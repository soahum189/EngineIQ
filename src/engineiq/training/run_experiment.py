"""Train one (dataset, model, seed) configuration.

Usage:
  python -m engineiq.training.run_experiment --dataset FD001 --model lstm --seed 42
  python -m engineiq.training.run_experiment --dataset FD001 --model lstm --smoke
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import torch

from engineiq.config import load_settings
from engineiq.data.loader import sha256
from engineiq.data.prepare import prepare_dataset
from engineiq.models.factory import NEURAL_MODELS, build_model, count_params
from engineiq.seeding import set_all_seeds
from engineiq.training.trainer import predict_cycles, train_model


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
    except Exception:
        return "unavailable"


def run(dataset: str, model_name: str, seed: int, smoke: bool = False, force: bool = False) -> None:
    cfg = load_settings()
    root = Path(cfg.paths.models)
    if smoke:
        root = root / "_smoke"
    out_dir = root / dataset / model_name / str(seed)
    meta_path = out_dir / "metadata.json"
    if meta_path.exists() and not force:
        print(f"SKIP (already trained): {out_dir}")
        return

    prep = prepare_dataset(dataset, cfg)       # split always uses cfg.seed (42)
    set_all_seeds(seed)                        # training seed varies
    model = build_model(model_name, len(prep.features), cfg.models)

    prefix = "smoke_" if smoke else ""
    log_path = (
        Path(cfg.paths.results) / "phase4" / "training_logs"
        / f"{prefix}{dataset}_{model_name}_{seed}.csv"
    )
    info = train_model(
        model, prep.X_train, prep.y_train, prep.X_val, prep.y_val,
        cfg.training, cfg.data.rul_cap, seed, log_path,
        epochs=3 if smoke else None,
        fail_on_collapse=not smoke,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out_dir / "model.pt")

    test_pred = predict_cycles(model, prep.X_test, cfg.data.rul_cap)
    sanity = {
        "val_rmse_capped": info["best_val_rmse_cycles"],
        "test_rmse_vs_raw_rul": float(np.sqrt(np.mean((test_pred - prep.y_test_raw) ** 2))),
    }
    meta = {
        "dataset": dataset, "model": model_name, "seed": seed, "smoke": smoke,
        "git_sha": _git_sha(),
        "config_hash": hashlib.sha256(
            json.dumps(cfg.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()[:16],
        "data_checksum": sha256(Path(cfg.paths.raw) / f"train_{dataset}.txt"),
        "n_features": len(prep.features), "features": prep.features,
        "param_count": count_params(model),
        "library_versions": {
            "python": sys.version.split()[0], "torch": torch.__version__,
            "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__,
        },
        **info, "sanity_check_only": sanity,
    }
    meta_path.write_text(json.dumps(meta, indent=2))
    print("\nDONE", json.dumps({**info, **sanity}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["FD001", "FD003"])
    ap.add_argument("--model", required=True, choices=list(NEURAL_MODELS))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--smoke", action="store_true", help="3 epochs, writes to models_store/_smoke")
    ap.add_argument("--force", action="store_true", help="retrain even if already done")
    a = ap.parse_args()
    run(a.dataset, a.model, a.seed, a.smoke, a.force)