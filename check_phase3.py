"""Phase 3 gate check: counts and leakage assertions."""
from engineiq.config import load_settings
from engineiq.data.labeling import add_rul
from engineiq.data.loader import load_cmapss
from engineiq.data.preprocess import apply_scaler, fit_scaler, select_features
from engineiq.data.splits import unit_split
from engineiq.data.windows import make_windows

EXPECTED = {
    "FD001": {"features": 18, "train": (14207, 30, 18), "val": (3524, 30, 18)},
    "FD003": {"features": 19, "train": (17522, 30, 19), "val": (4298, 30, 19)},
}

cfg = load_settings()
for s in cfg.data.subsets:
    train, test, rul = load_cmapss(s, cfg.paths.raw)
    df = add_rul(train, cfg.data.rul_cap)
    feats = select_features(df, cfg.data.flat_sensor_std_threshold)
    dropped = [c for c in [f"s{i}" for i in range(1, 22)] if c not in feats]
    tr_u, va_u = unit_split(df, cfg.data.val_fraction, cfg.seed)

    scaler = fit_scaler(df[df.unit.isin(tr_u)], feats)
    dfs = apply_scaler(df, scaler, feats)

    Xtr, ytr, utr, _ = make_windows(dfs[dfs.unit.isin(tr_u)], feats, cfg.data.window)
    Xva, yva, uva, _ = make_windows(dfs[dfs.unit.isin(va_u)], feats, cfg.data.window)
    assert set(utr).isdisjoint(set(uva)), "window-level leakage"

    exp = EXPECTED[s]
    print(f"\n{s}")
    print("  dropped flat sensors:", dropped)
    print("  n features:", len(feats), "| brief:", exp["features"])
    print("  X_train:", Xtr.shape, "| brief:", exp["train"])
    print("  X_val:  ", Xva.shape, "| brief:", exp["val"])
    print("  RUL max:", ytr.max(), "| RUL_raw max in train:", df["RUL_raw"].max())
    print("  total windows ok:", (Xtr.shape[0] + Xva.shape[0]) == (exp["train"][0] + exp["val"][0]))