import numpy as np
import pandas as pd

for ds in ["FD001", "FD003"]:
    y = np.load(f"results/phase5/predictions/truth_{ds}.npz")["y_test_raw"]
    print(ds, "test engines with true RUL > 125:", int((y > 125).sum()), "of", len(y))

t = pd.read_csv("results/phase6/uncertainty_table.csv")
x = t[t.split.isin(["test_raw", "test_capped"]) & (t.level == 0.9)]
print("\nAFTER-conformal 90% coverage, raw vs capped test labels")
print(x.pivot_table(index=["dataset", "model"], columns="split", values="after_picp").round(3))