import warnings

import lightgbm as lgb
import numpy as np

from engineiq.config import load_settings
from engineiq.data.prepare import prepare_dataset
from engineiq.models.gbm import _make, engineer_features

warnings.filterwarnings("ignore")
cfg = load_settings()
p = prepare_dataset("FD001", cfg, save=False)
F_tr, F_va, F_te = (engineer_features(x) for x in (p.X_train, p.X_val, p.X_test))
y_tr, y_va, y_te = p.y_train, p.y_val, p.y_test_raw
c = cfg.models["lightgbm"]
c300 = {**c, "n_estimators": 300}

point = _make(c, 42)
point.fit(F_tr, y_tr, eval_set=[(F_va, y_va)],
          callbacks=[lgb.early_stopping(c["early_stopping"], verbose=False)])
b_tr, b_va, b_te = point.predict(F_tr), point.predict(F_va), point.predict(F_te)
crit = y_va < 30


def report(tag, alpha, pv, pt, held_out_only=False):
    below_va = "n/a (fit on val)" if held_out_only else f"{np.mean(y_va <= pv):.3f}"
    print(f"  {tag:30s} alpha={alpha}: val share<=pred={below_va}  "
          f"TEST share<=pred={np.mean(y_te <= pt):.3f}  "
          f"mean pred (val, true<30)={pv[crit].mean():6.1f}  (val, all)={pv.mean():6.1f}")


def curve(m, tag):
    va = list(m.evals_result_["val"].values())[0]
    print(f"  {tag} val pinball by iteration: " +
          "  ".join(f"{it}:{va[it - 1]:.3f}" for it in (1, 10, 50, 100, 200, 300)))


for alpha in (0.9, 0.95):
    print(f"\n=== alpha={alpha}  (targets: share<=pred close to {alpha}) ===")

    mA = _make(c300, 42, objective="quantile", alpha=alpha, boost_from_average=False)
    mA.fit(F_tr, y_tr, eval_set=[(F_tr, y_tr), (F_va, y_va)], eval_names=["train", "val"])
    curve(mA, "A")
    report("A: start at 0", alpha, mA.predict(F_va), mA.predict(F_te))

    mB = _make(c300, 42, objective="quantile", alpha=alpha)
    mB.fit(F_tr, y_tr, init_score=b_tr, eval_set=[(F_tr, y_tr), (F_va, y_va)],
           eval_init_score=[b_tr, b_va], eval_names=["train", "val"])
    curve(mB, "B")
    report("B: start at point model", alpha, b_va + mB.predict(F_va), b_te + mB.predict(F_te))

    q = np.quantile(y_va - b_va, alpha)
    report("C: point + residual quantile", alpha, b_va + q, b_te + q, held_out_only=True)