import joblib
import numpy as np

for ds in ["FD001", "FD003"]:
    t = np.load(f"results/phase5/predictions/truth_{ds}.npz")
    y = t["y_val"]
    buckets = [("true<30", y < 30), ("30-100", (y >= 30) & (y < 100)), ("100+", y >= 100)]
    for model in ["lightgbm", "lstm"]:
        z = np.load(f"results/phase6/predictions/{ds}_{model}_42.npz")
        lo, hi, c = z["lo_val_90"], z["hi_val_90"], z["center_val"]
        print(f"\n{ds} {model} (seed 42, 90% interval, validation)")
        for name, m in buckets:
            cover = ((y >= lo) & (y <= hi))[m].mean()
            print(f"  {name:8s} n={m.sum():5d} true={y[m].mean():6.1f} center={c[m].mean():6.1f} "
                  f"lo={lo[m].mean():6.1f} hi={hi[m].mean():6.1f} "
                  f"width={(hi - lo)[m].mean():6.1f} cover={cover:.2f}")
    b = joblib.load(f"models_store/{ds}/lightgbm/42/model.joblib")
    print(f"\n{ds} lightgbm best_iteration (point): {b['point'].best_iteration_}")
    for a, mdl in sorted(b["quantiles"].items()):
        print(f"  alpha={a}: best_iteration={mdl.best_iteration_}")