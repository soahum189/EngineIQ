"""Roll sensor-level permutation importance up to components."""
from __future__ import annotations

import pandas as pd
import yaml


def rollup(imp_csv: str, map_yaml: str, out_csv: str) -> pd.DataFrame:
    m = yaml.safe_load(open(map_yaml, encoding="utf-8"))["sensors"]
    d = pd.read_csv(imp_csv)
    d["component"] = d.feature.map(lambda f: m.get(f, {}).get("component", "unmapped"))
    d.loc[d.kind == "operating_setting", "component"] = "operating_setting"
    # sum importance of a component's sensors within each (dataset, model, seed)
    g = (d.groupby(["dataset", "model", "seed", "component"])["importance_mean"]
           .sum().reset_index())
    out = g.groupby(["dataset", "model", "component"])["importance_mean"].agg(
        ["mean", "std"]).reset_index().rename(columns={"mean": "importance_mean",
                                                       "std": "std_over_seeds"})
    out.to_csv(out_csv, index=False)
    return out


if __name__ == "__main__":
    o = rollup("results/phase7/permutation_importance.csv",
               "configs/sensor_to_component.yaml",
               "results/phase7/component_importance.csv")
    print(o.sort_values(["dataset", "model", "importance_mean"],
                        ascending=[True, True, False]).round(2).to_string(index=False))