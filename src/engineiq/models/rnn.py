"""LSTM and GRU regressors."""
from __future__ import annotations

import torch
from torch import nn


class RNNRegressor(nn.Module):
    """Stacked LSTM or GRU -> last timestep -> MLP head with dropout -> scalar."""

    def __init__(
        self,
        cell: str,
        n_features: int,
        hidden: int = 64,
        layers: int = 2,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        rnn_cls = {"lstm": nn.LSTM, "gru": nn.GRU}[cell]
        # inter-layer dropout is only applied by PyTorch when layers > 1
        self.rnn = rnn_cls(
            input_size=n_features,
            hidden_size=hidden,
            num_layers=layers,
            batch_first=True,
            dropout=dropout if layers > 1 else 0.0,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (batch, window, features) -> (batch,)"""
        out, _ = self.rnn(x)
        return self.head(out[:, -1]).squeeze(-1)