"""Uncertainty estimation (Axis 2). Step 1: MC Dropout for the neural models."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn


def mc_dropout_predict(
    model: nn.Module,
    X: np.ndarray,
    rul_cap: int,
    passes: int = 50,
    batch_size: int = 1024,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """MC Dropout. Only nn.Dropout modules are switched to train mode;
    everything else stays in eval mode. Returns (mean, std, samples) in RUL cycles,
    where samples has shape (passes, N). The model is returned to eval mode.

    Note: nn.LSTM/nn.GRU inter-layer dropout is NOT active here (it follows the
    RNN module's own mode, which stays eval). MC Dropout therefore relies on
    the Dropout layer in each model's head."""
    model.eval()
    for m in model.modules():
        if isinstance(m, nn.Dropout):
            m.train()
    samples = np.empty((passes, len(X)), dtype=np.float32)
    try:
        with torch.no_grad(), torch.random.fork_rng():
            torch.manual_seed(seed)  # reproducible, without touching the global RNG
            for p in range(passes):
                for i in range(0, len(X), batch_size):
                    xb = torch.from_numpy(X[i : i + batch_size])
                    samples[p, i : i + batch_size] = model(xb).numpy() * rul_cap
    finally:
        model.eval()
    return samples.mean(axis=0), samples.std(axis=0), samples