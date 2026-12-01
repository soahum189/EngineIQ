"""Schema constants and validation for raw C-MAPSS frames."""
from __future__ import annotations

import numpy as np
import pandas as pd

OP_COLS = ["op1", "op2", "op3"]
SENSOR_COLS = [f"s{i}" for i in range(1, 22)]
COLUMNS = ["unit", "cycle", *OP_COLS, *SENSOR_COLS]

EXPECTED_SHAPES: dict[str, dict[str, tuple[int, int]]] = {
    "FD001": {"train": (20631, 26), "test": (13096, 26), "rul": (100, 1)},
    "FD003": {"train": (24720, 26), "test": (16596, 26), "rul": (100, 1)},
}


def validate_frame(df: pd.DataFrame) -> None:
    """Raise AssertionError if a train/test frame violates the schema."""
    assert list(df.columns) == COLUMNS, "unexpected columns"
    assert df.shape[1] == 26, "expected 26 columns"
    assert not df.isna().any().any(), "NaN values present"
    assert pd.api.types.is_integer_dtype(df["unit"]), "unit must be integer"
    assert pd.api.types.is_integer_dtype(df["cycle"]), "cycle must be integer"

    units = sorted(df["unit"].unique())
    assert units == list(range(1, len(units) + 1)), "unit ids not contiguous from 1"

    for unit, g in df.groupby("unit"):
        cycles = g["cycle"].to_numpy()
        expected = np.arange(1, len(cycles) + 1)
        assert np.array_equal(cycles, expected), f"cycles not contiguous for unit {unit}"