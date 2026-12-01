"""RUL -> health state (thresholds from configs/base.yaml: health)."""
from __future__ import annotations

import numpy as np

HEALTHY, WARNING, CRITICAL = "Healthy", "Warning", "Critical"


def classify(rul, healthy_above: float = 100.0, critical_below: float = 30.0):
    """Healthy: RUL > healthy_above.  Critical: RUL < critical_below.
    Warning: everything in between, boundaries 30 and 100 included.
    Accepts a scalar (returns str) or an array (returns an array of str)."""
    r = np.asarray(rul, dtype=float)
    out = np.where(r > healthy_above, HEALTHY, np.where(r < critical_below, CRITICAL, WARNING))
    return str(out) if out.ndim == 0 else out