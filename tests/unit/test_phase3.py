import numpy as np
import pandas as pd
import pytest

from engineiq.data.labeling import add_rul
from engineiq.data.preprocess import fit_scaler
from engineiq.data.splits import unit_split
from engineiq.data.windows import make_last_windows, make_windows
from engineiq.evaluation.metrics import bucketed_rmse, mae, nasa_score, rmse


def toy(n_units: int = 10, n_cycles: int = 40) -> pd.DataFrame:
    rng = np.random.RandomState(0)
    rows = []
    for u in range(1, n_units + 1):
        for c in range(1, n_cycles + 1):
            rows.append([u, c, *rng.rand(3), *rng.rand(21)])
    cols = ["unit", "cycle", "op1", "op2", "op3"] + [f"s{i}" for i in range(1, 22)]
    return pd.DataFrame(rows, columns=cols)


def test_nasa_hand_check():
    # true 50, predicted 40 (early) -> 1.158 ; predicted 60 (late) -> 1.718
    assert nasa_score(np.array([50.0]), np.array([40.0])) == pytest.approx(1.158, abs=1e-3)
    assert nasa_score(np.array([50.0]), np.array([60.0])) == pytest.approx(1.718, abs=1e-3)


def test_late_penalised_more_than_early():
    t = np.array([50.0])
    assert nasa_score(t, t + 10) > nasa_score(t, t - 10)


def test_basic_metrics():
    t = np.array([10.0, 20.0, 30.0])
    p = np.array([12.0, 18.0, 30.0])
    assert mae(t, p) == pytest.approx(4 / 3)
    assert rmse(t, p) == pytest.approx(np.sqrt(8 / 3))
    assert set(bucketed_rmse(t, p)) == {"0-30", "30-100", "100-125"}


def test_rul_cap_keeps_raw():
    df = add_rul(toy(), cap=25)
    assert df["RUL"].max() == 25
    assert df["RUL_raw"].max() == 39


def test_split_is_disjoint_and_complete():
    df = toy()
    tr, va = unit_split(df, 0.2, 42)
    assert tr.isdisjoint(va)
    assert len(va) == 2 and len(tr) == 8
    assert tr | va == set(range(1, 11))


def test_window_shapes():
    df = add_rul(toy(), 125)
    X, y, u, e = make_windows(df, ["op1", "s2"], 30)
    assert X.shape == (10 * (40 - 29), 30, 2)
    assert len(y) == len(u) == len(e) == len(X)
    assert e.min() == 30  # first window ends at cycle 30


def test_last_window_padding():
    df = toy(n_units=1, n_cycles=10)
    X, u, e = make_last_windows(df, ["s2"], 30)
    assert X.shape == (1, 30, 1)
    assert np.allclose(X[0, 0], X[0, 19])  # left padded with the first row
    assert e[0] == 10


def test_scaler_ignores_validation_units():
    df = toy()
    df.loc[df.unit == 10, "s2"] = 100.0  # extreme values only in a "validation" unit
    train_df = df[df.unit.isin(range(1, 9))]
    scaler = fit_scaler(train_df, ["s2"])
    assert scaler.data_max_[0] <= 1.0  # never saw the 100.0