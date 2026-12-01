"""Load C-MAPSS raw files, verify shapes, write checksums."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from engineiq.config import load_settings
from engineiq.data.schema import COLUMNS, EXPECTED_SHAPES, validate_frame


def _read(path: Path) -> pd.DataFrame:
    """Raw files have no header, are whitespace separated, and may have trailing spaces."""
    return pd.read_csv(path, sep=r"\s+", header=None, usecols=range(26), names=COLUMNS)


def load_cmapss(
    subset: str, raw_dir: str | Path = "data/raw"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (train, test, rul) frames for a subset such as 'FD001'."""
    raw = Path(raw_dir)
    train = _read(raw / f"train_{subset}.txt")
    test = _read(raw / f"test_{subset}.txt")
    rul = pd.read_csv(raw / f"RUL_{subset}.txt", header=None, names=["RUL"], sep=r"\s+")
    validate_frame(train)
    validate_frame(test)
    return train, test, rul


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_checksums(subsets: list[str], raw_dir: str | Path = "data/raw") -> None:
    """Write SHA-256 checksums for the files we actually use (not FD002/FD004)."""
    raw = Path(raw_dir)
    lines = []
    for s in subsets:
        for prefix in ("train", "test", "RUL"):
            p = raw / f"{prefix}_{s}.txt"
            lines.append(f"{sha256(p)}  {p.name}")
    (raw / "CHECKSUMS.txt").write_text("\n".join(lines) + "\n")


def verify_shapes(subsets: list[str], raw_dir: str | Path = "data/raw") -> dict:
    """Check all shapes against the brief. Raises AssertionError on mismatch."""
    report: dict = {}
    for s in subsets:
        train, test, rul = load_cmapss(s, raw_dir)
        got = {"train": train.shape, "test": test.shape, "rul": rul.shape}
        for key, shape in got.items():
            expected = EXPECTED_SHAPES[s][key]
            assert shape == expected, f"{s} {key}: got {shape}, expected {expected}"
        report[s] = {k: list(v) for k, v in got.items()}
    return report


if __name__ == "__main__":
    cfg = load_settings()
    write_checksums(cfg.data.subsets, cfg.paths.raw)
    report = verify_shapes(cfg.data.subsets, cfg.paths.raw)
    out = Path(cfg.paths.results) / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    (out / "dataset_verification.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print("ALL SHAPES MATCH THE BRIEF")