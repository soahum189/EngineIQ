"""Phase 6b: split-conformal adjustment (CQR-style), fit on validation engines only.

Raw numbers stay visible: every output row has before_* and after_* columns.
Usage: python -m engineiq.evaluation.conformal
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from engineiq.config import load_settings

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]
N_REPEATS = 20  # random engine splits of the validation set (calibration half / held-out half)


def conformal_q(lo: np.ndarray, hi: np.ndarray, y: np.ndarray, level: float) -> float:
    """Split-conformal correction: widen [lo, hi] by q on each side."""
    scores = np.maximum(lo - y, y - hi)
    n = len(scores)
    k = int(np.ceil((n + 1) * level))
    return float(np.sort(scores)[min(k, n) - 1])


def main() -> None:
    from engineiq.evaluation.run_uncertainty import interval_metrics

    cfg = load_settings()
    levels = [float(x) for x in cfg.uncertainty["levels"]]
    out = Path(cfg.paths.results) / "phase6"
    truth_dir = Path(cfg.paths.results) / "phase5" / "predictions"
    rng = np.random.RandomState(cfg.seed)
    keys = ["picp", "mpiw", "picp_crit", "mpiw_crit"]
    rows: list[dict] = []

    for ds in cfg.data.subsets:
        t = np.load(truth_dir / f"truth_{ds}.npz")
        y_val, units = t["y_val"], t["units_val"]
        engines = np.unique(units)
        # identical splits for every model and seed
        splits = []
        for _ in range(N_REPEATS):
            perm = rng.permutation(engines)
            splits.append(np.isin(units, perm[: len(perm) // 2]))  # True = calibration windows
        tests = {"test_raw": t["y_test_raw"], "test_capped": t["y_test_capped"]}

        for model in MODELS:
            for seed in cfg.training_seeds:
                z = np.load(out / "predictions" / f"{ds}_{model}_{seed}.npz")
                for lv in levels:
                    tag = int(round(lv * 100))
                    lo_v, hi_v = z[f"lo_val_{tag}"], z[f"hi_val_{tag}"]
                    lo_t, hi_t = z[f"lo_test_{tag}"], z[f"hi_test_{tag}"]
                    per: dict[str, list] = {"val_heldout": [], "test_raw": [], "test_capped": []}
                    qs = []
                    for cal in splits:
                        ev = ~cal
                        q = conformal_q(lo_v[cal], hi_v[cal], y_val[cal], lv)
                        qs.append(q)
                        per["val_heldout"].append((
                            interval_metrics(y_val[ev], lo_v[ev], hi_v[ev]),
                            interval_metrics(y_val[ev], lo_v[ev] - q, hi_v[ev] + q)))
                        for name, y in tests.items():
                            per[name].append((
                                interval_metrics(y, lo_t, hi_t),
                                interval_metrics(y, lo_t - q, hi_t + q)))
                    for split, pairs in per.items():
                        before = pd.DataFrame([p[0] for p in pairs]).mean()
                        after = pd.DataFrame([p[1] for p in pairs]).mean()
                        row = {"dataset": ds, "model": model, "seed": seed,
                               "split": split, "level": lv, "q_cycles": float(np.mean(qs))}
                        row.update({f"before_{k}": float(before[k]) for k in keys})
                        row.update({f"after_{k}": float(after[k]) for k in keys})
                        rows.append(row)
        print("done", ds, flush=True)

    per_run = pd.DataFrame(rows)
    per_run.to_csv(out / "per_run_conformal.csv", index=False)

    g = per_run.groupby(["dataset", "model", "split", "level"])
    table = g.agg(
        q_cycles=("q_cycles", "mean"),
        before_picp=("before_picp", "mean"), after_picp=("after_picp", "mean"),
        after_picp_std=("after_picp", "std"),
        before_mpiw=("before_mpiw", "mean"), after_mpiw=("after_mpiw", "mean"),
        before_picp_crit=("before_picp_crit", "mean"), after_picp_crit=("after_picp_crit", "mean"),
        before_mpiw_crit=("before_mpiw_crit", "mean"), after_mpiw_crit=("after_mpiw_crit", "mean"),
    ).reset_index()
    table.to_csv(out / "uncertainty_table.csv", index=False)

    pd.set_option("display.width", 230)
    cols = ["dataset", "model", "level", "q_cycles", "before_picp", "after_picp",
            "before_mpiw", "after_mpiw", "after_picp_crit", "after_mpiw_crit"]
    for split in ("val_heldout", "test_raw"):
        print(f"\n=== {split}: before vs after conformal (mean over 5 seeds) ===")
        print(table[table.split == split][cols].round(3).to_string(index=False))

    table["gap_before"] = (table["before_picp"] - table["level"]).abs()
    table["gap_after"] = (table["after_picp"] - table["level"]).abs()
    cal = table.groupby(["dataset", "model", "split"])[["gap_before", "gap_after"]].mean().round(3)
    print("\n=== calibration error (mean |coverage - nominal| over 3 levels) ===")
    print(cal.loc[cal.index.get_level_values("split").isin(["val_heldout", "test_raw"])].to_string())

    print("\n=== STATEMENT (90% level, mean over seeds) ===")
    def word(gap: float) -> str:
        return ("OVERCONFIDENT" if gap < -0.02 else
                "UNDERCONFIDENT" if gap > 0.02 else "close to nominal")
    for split in ("val_heldout", "test_raw"):
        for _, r in table[(table.split == split) & (table.level == 0.9)].iterrows():
            print(f"{split:11s} {r['dataset']} {r['model']:9s} "
                  f"before {r['before_picp']:.3f} ({word(r['before_picp'] - 0.9)}) -> "
                  f"after {r['after_picp']:.3f} ({word(r['after_picp'] - 0.9)}), "
                  f"width {r['before_mpiw']:.1f} -> {r['after_mpiw']:.1f}")
    print("\nSaved to", out)


if __name__ == "__main__":
    main()