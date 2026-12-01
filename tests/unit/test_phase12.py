"""Phase 12: the three-axis table and generated RESULTS.md, on toy CSVs."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from engineiq.evaluation.three_axis import build, render


def _toy(res: Path, distinguishable: bool = False) -> None:
    (res / "phase5").mkdir(parents=True)
    (res / "phase6").mkdir()
    acc, unc, pw = [], [], []
    for m, rmse in (("gru", 14.0), ("lightgbm", 13.5)):
        for split in ("test_raw", "test_capped", "val"):
            acc.append({"dataset": "FD001", "model": m, "split": split, "rmse_mean": rmse,
                        "rmse_std": 0.0 if m == "lightgbm" else 0.3, "rmse_ci_lo": rmse - 2,
                        "rmse_ci_hi": rmse + 2, "nasa_mean": 300.0})
        for split, cov in (("val_heldout", 0.9), ("test_raw", 0.8), ("test_capped", 0.88)):
            unc.append({"dataset": "FD001", "model": m, "split": split, "level": 0.9, "after_picp": cov,
                        "after_picp_std": 0.01, "before_picp": 0.6, "after_mpiw": 40.0 if m == "gru" else 35.0,
                        "before_mpiw": 20.0})
    for split in ("test_raw", "test_capped"):
        pw.append({"dataset": "FD001", "split": split, "model_a": "gru", "model_b": "lightgbm",
                   "verdict": "distinguishable" if distinguishable else "NOT distinguishable"})
    pd.DataFrame(acc).to_csv(res / "phase5/accuracy_table.csv", index=False)
    pd.DataFrame(pw).to_csv(res / "phase5/pairwise_tests.csv", index=False)
    pd.DataFrame(unc).to_csv(res / "phase6/uncertainty_table.csv", index=False)


def test_three_axis_tied_accuracy(tmp_path: Path):
    _toy(tmp_path)
    t, v, extra = build(tmp_path)
    assert len(t) == 2 and set(t.model) == {"gru", "lightgbm"} and not extra["axis3"]
    md = render(t, v, extra)
    assert "0 of 1 model pairs distinguishable" in md and "Accuracy does not pick a model" in md
    assert "no single model is named the winner" in md and "PENDING" in md
    assert "narrowest intervals LightGBM (35.0 cycles)" in md and "deterministic training" in md


def test_three_axis_when_accuracy_differs(tmp_path: Path):
    _toy(tmp_path, distinguishable=True)
    md = render(*build(tmp_path))
    assert "2 test-set pairs are distinguishable" in md and "Accuracy does not pick" not in md
