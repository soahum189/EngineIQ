"""Phase 5 figures, drawn from the saved predictions.

Usage: python -m engineiq.evaluation.plots_accuracy
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from engineiq.config import load_settings

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]
COLORS = {"lstm": "tab:blue", "gru": "tab:orange", "cnn_lstm": "tab:green", "lightgbm": "tab:red"}


def load_mean_preds(pred_dir: Path, dataset: str, model: str, seeds: list[int]):
    vals, tests = [], []
    for s in seeds:
        z = np.load(pred_dir / f"{dataset}_{model}_{s}.npz")
        vals.append(z["val"])
        tests.append(z["test"])
    return np.mean(vals, axis=0), np.mean(tests, axis=0)


def main() -> None:
    cfg = load_settings()
    out = Path(cfg.paths.results) / "phase5"
    pred_dir = out / "predictions"
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    for ds in cfg.data.subsets:
        truth = np.load(pred_dir / f"truth_{ds}.npz")
        y_val, units_val, end_val = truth["y_val"], truth["units_val"], truth["end_val"]
        y_test = truth["y_test_raw"]
        preds = {m: load_mean_preds(pred_dir, ds, m, cfg.training_seeds) for m in MODELS}
        lim = float(max(y_test.max(), 130))

        # 1. predicted vs true (official test, raw RUL)
        fig, axes = plt.subplots(1, 4, figsize=(18, 4.5), sharex=True, sharey=True)
        for ax, m in zip(axes, MODELS):
            ax.scatter(y_test, preds[m][1], s=14, alpha=0.7, color=COLORS[m])
            ax.plot([0, lim], [0, lim], "k--", lw=1)
            ax.set_title(m)
            ax.set_xlabel("true RUL (cycles)")
        axes[0].set_ylabel("predicted RUL (cycles)")
        fig.suptitle(f"{ds}: predicted vs true, official test set (mean over 5 seeds)")
        fig.tight_layout()
        fig.savefig(fig_dir / f"{ds}_scatter_test.png", dpi=130)
        plt.close(fig)

        # 2. error vs true RUL (official test)
        fig, axes = plt.subplots(1, 4, figsize=(18, 4.5), sharex=True, sharey=True)
        for ax, m in zip(axes, MODELS):
            ax.scatter(y_test, preds[m][1] - y_test, s=14, alpha=0.7, color=COLORS[m])
            ax.axhline(0, color="k", lw=1)
            ax.set_title(m)
            ax.set_xlabel("true RUL (cycles)")
        axes[0].set_ylabel("error = predicted - true")
        fig.suptitle(f"{ds}: error vs true RUL, official test set")
        fig.tight_layout()
        fig.savefig(fig_dir / f"{ds}_error_vs_rul_test.png", dpi=130)
        plt.close(fig)

        # 3. per-engine RUL trajectories (validation engines, 5 spread across the list)
        units = np.unique(units_val)
        chosen = units[np.linspace(0, len(units) - 1, 5).astype(int)]
        fig, axes = plt.subplots(1, 5, figsize=(22, 4.2), sharey=True)
        for ax, u in zip(axes, chosen):
            mask = units_val == u
            ax.plot(end_val[mask], y_val[mask], "k--", lw=2, label="true (capped)")
            for m in MODELS:
                ax.plot(end_val[mask], preds[m][0][mask], color=COLORS[m], lw=1.2, label=m)
            ax.set_title(f"engine {u}")
            ax.set_xlabel("cycle")
        axes[0].set_ylabel("RUL (cycles)")
        axes[0].legend(fontsize=8)
        fig.suptitle(f"{ds}: RUL trajectories, validation engines (mean over 5 seeds)")
        fig.tight_layout()
        fig.savefig(fig_dir / f"{ds}_trajectories_val.png", dpi=130)
        plt.close(fig)

        # 4. residual histograms (validation windows)
        fig, axes = plt.subplots(1, 4, figsize=(18, 4), sharex=True, sharey=True)
        for ax, m in zip(axes, MODELS):
            r = preds[m][0] - y_val
            ax.hist(r, bins=50, color=COLORS[m], alpha=0.8)
            ax.axvline(0, color="k", lw=1)
            ax.set_title(f"{m}  mean={r.mean():.1f}  std={r.std():.1f}")
            ax.set_xlabel("residual = predicted - true (cycles)")
        fig.suptitle(f"{ds}: residuals, validation windows")
        fig.tight_layout()
        fig.savefig(fig_dir / f"{ds}_residuals_val.png", dpi=130)
        plt.close(fig)
        print("saved figures for", ds)

    print("Saved to", fig_dir)


if __name__ == "__main__":
    main()