import json
from pathlib import Path

import pandas as pd

rows = []
for p in sorted(Path("models_store").glob("FD*/*/*/metadata.json")):
    m = json.loads(p.read_text())
    s = m["sanity_check_only"]
    rows.append(dict(
        dataset=m["dataset"], model=m["model"], seed=m["seed"],
        val_rmse=s["val_rmse_capped"], test_rmse=s["test_rmse_vs_raw_rul"],
        pred_std=m["val_pred_std_cycles"], secs=m["train_seconds"],
    ))

df = pd.DataFrame(rows)
print("total runs:", len(df), "(expected 40)")
print("min pred_std across all runs:", round(df.pred_std.min(), 1), "(must be well above 1)")
print("total training time (min):", round(df.secs.sum() / 60, 1))

g = df.groupby(["dataset", "model"]).agg(
    n=("seed", "count"),
    val_mean=("val_rmse", "mean"), val_std=("val_rmse", "std"),
    test_mean=("test_rmse", "mean"), test_std=("test_rmse", "std"),
    min_pred_std=("pred_std", "min"),
).round(2)
print()
print(g.to_string())