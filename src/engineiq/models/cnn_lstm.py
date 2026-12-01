"""1D-CNN + LSTM regressor."""
from __future__ import annotations

import torch
from torch import nn


class CNNLSTMRegressor(nn.Module):
    """Conv1d over time -> ReLU -> LSTM -> last timestep -> MLP head -> scalar."""

    def __init__(
        self,
        n_features: int,
        channels: int = 32,
        kernel: int = 3,
        hidden: int = 64,
        layers: int = 1,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        self.conv = nn.Conv1d(n_features, channels, kernel_size=kernel, padding=kernel // 2)
        self.act = nn.ReLU()
        self.lstm = nn.LSTM(
            input_size=channels,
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
        z = self.act(self.conv(x.transpose(1, 2)))  # (B, C, W)
        out, _ = self.lstm(z.transpose(1, 2))       # (B, W, hidden)
        return self.head(out[:, -1]).squeeze(-1)
        