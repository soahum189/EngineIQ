"""Phase 11: score the human relevance labels (PRIMARY Axis 3 evidence).

Input: data/knowledge_base/relevance_labels.csv, column ``label_0_1_2`` filled by
the annotator (0 = irrelevant, 1 = related background, 2 = directly relevant and
enough to support a claim). Unlabelled rows are ignored and counted.

Per (dataset, model) and per model over both datasets: mean label, share >= 1
(useful), share == 2 (sufficient), each with a 95% bootstrap CI over pairs.
With 5 pairs per (dataset, model) the CIs will be very wide; the report must say
so (single annotator, limitation g).

Output: results/phase11/relevance_summary.csv. CLI: python -m engineiq.rag.eval_relevance
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def summarise_labels(df: pd.DataFrame, n_boot: int = 2000, seed: int = 42) -> pd.DataFrame:
    lab = pd.to_numeric(df["label_0_1_2"], errors="coerce")
    bad = lab.notna() & ~lab.isin([0, 1, 2])
    if bad.any():
        raise ValueError(f"labels must be 0, 1 or 2; bad rows: {list(df.index[bad])}")
    d = df.assign(label=lab).dropna(subset=["label"])
    rng = np.random.default_rng(seed)
    rows = []
    groups = [(("all", m), g) for m, g in d.groupby("model")] + list(d.groupby(["dataset", "model"]))
    for (ds, model), g in groups:
        v = g["label"].to_numpy(float)
        idx = rng.integers(0, len(v), size=(n_boot, len(v)))
        for name, x in (("mean_label", v), ("share_useful", (v >= 1).astype(float)),
                        ("share_sufficient", (v == 2).astype(float))):
            m = x[idx].mean(axis=1)
            rows.append({"dataset": ds, "model": model, "metric": name, "mean": x.mean(),
                         "ci_low": float(np.percentile(m, 2.5)), "ci_high": float(np.percentile(m, 97.5)),
                         "n_pairs": len(v)})
    return pd.DataFrame(rows)


def main() -> None:
    from engineiq.config import load_settings

    cfg = load_settings()
    path = Path(cfg.rag["kb_dir"]) / "relevance_labels.csv"
    df = pd.read_csv(path)
    n_lab = pd.to_numeric(df["label_0_1_2"], errors="coerce").notna().sum()
    print(f"{n_lab} of {len(df)} pairs labelled")
    if n_lab == 0:
        print("nothing to score yet: fill label_0_1_2 with 0, 1 or 2")
        return
    out = Path(cfg.paths.results) / "phase11" / "relevance_summary.csv"
    s = summarise_labels(df, int(cfg.evaluation["bootstrap_resamples"]), int(cfg.seed))
    s.to_csv(out, index=False, float_format="%.4f")
    print(s.round(3).to_string(index=False))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
