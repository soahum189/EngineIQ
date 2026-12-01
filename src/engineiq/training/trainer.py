"""Shared training loop for the neural models."""
from __future__ import annotations

import copy
import csv
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class CollapseError(RuntimeError):
    """Raised when a model predicts (almost) a constant on the validation set."""


def predict_scaled(model: nn.Module, X: np.ndarray, batch_size: int = 1024) -> np.ndarray:
    """Deterministic (eval-mode) predictions in the scaled target space."""
    model.eval()
    outs = []
    with torch.no_grad():
        for i in range(0, len(X), batch_size):
            outs.append(model(torch.from_numpy(X[i : i + batch_size])).numpy())
    return np.concatenate(outs)


def predict_cycles(model: nn.Module, X: np.ndarray, rul_cap: int) -> np.ndarray:
    """Predictions converted back to RUL cycles."""
    return predict_scaled(model, X) * rul_cap


def train_model(
    model: nn.Module,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    tcfg: dict[str, Any],
    rul_cap: int,
    seed: int,
    log_path: Path,
    epochs: int | None = None,
    fail_on_collapse: bool = True,
) -> dict[str, Any]:
    """Train with Adam, ReduceLROnPlateau, early stopping, grad clipping,
    best-state restore and a collapse detector. Targets are scaled to [0, 1]."""
    epochs = epochs or int(tcfg["epochs"])
    patience = int(tcfg.get("early_stopping_patience", 6))
    opt = torch.optim.Adam(model.parameters(), lr=tcfg["lr"], weight_decay=tcfg["weight_decay"])
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=3)
    loss_fn = nn.MSELoss()

    g = torch.Generator()
    g.manual_seed(seed)
    ds = TensorDataset(
        torch.from_numpy(X_train), torch.from_numpy(y_train / rul_cap).float()
    )
    loader = DataLoader(ds, batch_size=int(tcfg["batch_size"]), shuffle=True, generator=g)
    yv = torch.from_numpy(y_val / rul_cap).float()

    log_path.parent.mkdir(parents=True, exist_ok=True)
    best_loss, best_state, best_epoch, bad = float("inf"), None, 0, 0
    t0 = time.time()
    rows: list[dict[str, float]] = []

    for epoch in range(1, epochs + 1):
        model.train()
        total, n = 0.0, 0
        for xb, yb in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), float(tcfg["grad_clip"]))
            opt.step()
            total += loss.item() * len(xb)
            n += len(xb)

        preds = predict_scaled(model, X_val)
        val_loss = float(loss_fn(torch.from_numpy(preds), yv).item())
        row = {
            "epoch": epoch,
            "train_loss": total / n,
            "val_loss": val_loss,
            "val_rmse_cycles": float(np.sqrt(val_loss) * rul_cap),
            "val_pred_std_cycles": float(preds.std() * rul_cap),
            "lr": opt.param_groups[0]["lr"],
            "seconds": time.time() - t0,
        }
        rows.append(row)
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()})
        sched.step(val_loss)

        if val_loss < best_loss - 1e-7:
            best_loss, best_epoch, bad = val_loss, epoch, 0
            best_state = copy.deepcopy(model.state_dict())
        else:
            bad += 1
            if bad >= patience:
                break

    with open(log_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    if best_state is not None:
        model.load_state_dict(best_state)
    final = predict_cycles(model, X_val, rul_cap)
    pred_std = float(final.std())
    collapsed = pred_std < float(tcfg["collapse_std_threshold"])
    if collapsed and fail_on_collapse:
        raise CollapseError(
            f"Model collapsed: validation prediction std = {pred_std:.4f} cycles "
            f"(threshold {tcfg['collapse_std_threshold']}). Do NOT use this run."
        )
    return {
        "best_epoch": best_epoch,
        "epochs_run": len(rows),
        "best_val_rmse_cycles": float(np.sqrt(best_loss) * rul_cap),
        "val_pred_std_cycles": pred_std,
        "collapsed": collapsed,
        "train_seconds": time.time() - t0,
    }