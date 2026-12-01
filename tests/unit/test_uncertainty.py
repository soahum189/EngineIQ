import numpy as np
import torch

from engineiq.evaluation.uncertainty import mc_dropout_predict
from engineiq.models.factory import build_model


def _model(dropout: float):
    cfg = {"lstm": {"hidden": 8, "layers": 1, "dropout": dropout}}
    torch.manual_seed(0)
    return build_model("lstm", 4, cfg)


def _x():
    return np.random.RandomState(0).rand(16, 30, 4).astype(np.float32)


def test_passes_differ_when_dropout_active():
    _, std, samples = mc_dropout_predict(_model(0.5), _x(), rul_cap=125, passes=10)
    assert samples.shape == (10, 16)
    assert not np.allclose(samples[0], samples[1])
    assert std.min() > 0


def test_passes_identical_when_dropout_off():
    _, std, samples = mc_dropout_predict(_model(0.0), _x(), rul_cap=125, passes=10)
    assert np.allclose(samples[0], samples[1])
    assert std.max() < 1e-4


def test_model_returns_to_eval_mode():
    m = _model(0.5)
    mc_dropout_predict(m, _x(), rul_cap=125, passes=3)
    assert not m.training
    assert all(not mod.training for mod in m.modules())


def test_same_seed_is_reproducible():
    m = _model(0.5)
    a = mc_dropout_predict(m, _x(), 125, passes=5, seed=7)[2]
    b = mc_dropout_predict(m, _x(), 125, passes=5, seed=7)[2]
    assert np.array_equal(a, b)