import numpy as np

from engineiq.config import load_settings
from engineiq.evaluation.health import classify


def test_boundaries():
    assert classify(30.0) == "Warning"
    assert classify(29.999) == "Critical"
    assert classify(100.0) == "Warning"
    assert classify(100.001) == "Healthy"


def test_extremes():
    assert classify(0.0) == "Critical"
    assert classify(125.0) == "Healthy"


def test_vectorized_matches_scalar():
    r = np.array([0, 29.9, 30, 65, 100, 100.1, 125])
    got = classify(r)
    assert got.shape == r.shape
    assert list(got) == [classify(float(x)) for x in r]


def test_config_thresholds_match_brief():
    h = load_settings().health
    assert h["healthy_above"] == 100 and h["critical_below"] == 30