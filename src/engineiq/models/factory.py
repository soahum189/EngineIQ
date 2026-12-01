"""Build neural models by name from config."""
from __future__ import annotations

from typing import Any

from torch import nn

from engineiq.models.cnn_lstm import CNNLSTMRegressor
from engineiq.models.rnn import RNNRegressor

NEURAL_MODELS = ("lstm", "gru", "cnn_lstm")


def build_model(name: str, n_features: int, model_cfg: dict[str, Any]) -> nn.Module:
    """Create a neural model. `model_cfg` is settings.models (dict of dicts)."""
    if name in ("lstm", "gru"):
        c = model_cfg[name]
        return RNNRegressor(name, n_features, c["hidden"], c["layers"], c["dropout"])
    if name == "cnn_lstm":
        c = model_cfg[name]
        return CNNLSTMRegressor(
            n_features, c["channels"], c["kernel"], c["hidden"], c["layers"], c["dropout"]
        )
    raise ValueError(f"unknown neural model: {name}")


def count_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)