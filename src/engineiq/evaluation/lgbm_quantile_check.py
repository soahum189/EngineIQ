"""Reproduce the LightGBM upper-quantile failure and compare the three fixes (FD001, seed 42).

Saved models are read for variant A (the adopted fix); the default start value and
variant B are refit here because their models were not kept. C uses no trees.
Usage: python -m engineiq.evaluation.lgbm_quantile_check
Outputs: results/paper/lgbm_quantile_check.csv, results/paper/lgbm_best_iterations.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from engineiq.config import load_settings
from engineiq.data.prepare import prepare_dataset
from engineiq.models.gbm import _make, engineer_features

warnings.filterwarnings("ignore")
UPPER = (0.9, 0.95, 0.975)


def pinball(y: np.ndarray, p: np.ndarray, a: float) -> float:
    d = y - p
    return float(np.mean(np.maximum(a * d, (a - 1) * d)))


def main() -> None:
    cfg = load_settings()
    out = Path(cfg.paths.results) / "paper"
    out.mkdir(parents=True, exist_ok=True)
    c = cfg.models["lightgbm"]
    stop = [lgb.early_stopping(c["early_stopping"], verbose=False)]

    p = prepare_dataset("FD001", cfg, save=False)
    F_tr, F_va, F_te = (engineer_features(x) for x in (p.X_train, p.X_val, p.X_test))
    y_tr, y_va, y_te = p.y_train, p.y_val, p.y_test_raw
    bundle = joblib.load(Path(cfg.paths.models) / "FD001" / "lightgbm" / "42" / "model.joblib")
    b_tr, b_va, b_te = (bundle["point"].predict(F) for F in (F_tr, F_va, F_te))

    rows = []

    def add(variant: str, a: float, pv: np.ndarray, pt: np.ndarray, best: int | None) -> None:
        rows.append({"variant": variant, "alpha": a, "best_iteration": best,
                     "val_pinball": pinball(y_va, pv, a),
                     "val_share_below": float(np.mean(y_va <= pv)),
                     "test_share_below": float(np.mean(y_te <= pt)),
                     "n_distinct_val_predictions": len(np.unique(np.round(pv, 6))),
                     "max_val_prediction": float(pv.max())})

    for a in UPPER:
        m0 = _make(c, 42, objective="quantile", alpha=a)  # default start value (the failure)
        m0.fit(F_tr, y_tr, eval_X=F_va, eval_y=y_va, callbacks=stop)
        add("default start (failure)", a, m0.predict(F_va), m0.predict(F_te), m0.best_iteration_)

        mA = bundle["quantiles"][a]  # adopted fix, as saved
        add("A: start at 0 (adopted)", a, mA.predict(F_va), mA.predict(F_te), mA.best_iteration_)

        mB = _make(c, 42, objective="quantile", alpha=a)
        mB.fit(F_tr, y_tr, init_score=b_tr, eval_X=F_va, eval_y=y_va, eval_init_score=[b_va],
               callbacks=stop)
        add("B: start at point model", a, b_va + mB.predict(F_va), b_te + mB.predict(F_te),
            mB.best_iteration_)

        q = float(np.quantile(y_va - b_va, a))
        add("C: point + val residual quantile", a, b_va + q, b_te + q, None)

    pd.DataFrame(rows).to_csv(out / "lgbm_quantile_check.csv", index=False)

    best = []
    for ds in cfg.data.subsets:
        for seed in cfg.training_seeds:
            bnd = joblib.load(Path(cfg.paths.models) / ds / "lightgbm" / str(seed) / "model.joblib")
            for a, m in sorted(bnd["quantiles"].items()):
                best.append({"dataset": ds, "seed": seed, "alpha": a, "best_iteration": m.best_iteration_})
    pd.DataFrame(best).to_csv(out / "lgbm_best_iterations.csv", index=False)
    print("Saved to", out)


if __name__ == "__main__":
    main()
