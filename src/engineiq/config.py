"""Typed configuration loaded from YAML."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel


class Paths(BaseModel):
    raw: Path
    processed: Path
    results: Path
    models: Path


class DataCfg(BaseModel):
    subsets: list[str]
    window: int
    rul_cap: int
    val_fraction: float
    flat_sensor_std_threshold: float


class Settings(BaseModel):
    seed: int
    training_seeds: list[int]
    paths: Paths
    data: DataCfg
    training: dict[str, Any]
    models: dict[str, Any]
    uncertainty: dict[str, Any]
    health: dict[str, Any]
    attribution: dict[str, Any]
    evaluation: dict[str, Any]
    rag: dict[str, Any] = {}  # Phases 8-11; optional so older configs still load


def load_settings(path: str | Path = "configs/base.yaml") -> Settings:
    """Load and validate the YAML config."""
    with open(path) as f:
        return Settings(**yaml.safe_load(f))