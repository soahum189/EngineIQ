"""Phase 11 (Axis 3, "RAG compatibility"): do the four models lead to different evidence?

Two steps, run as separate processes (step 1 needs PyTorch for the neural models;
keeping step 2 apart avoids loading PyTorch and the retriever in one process):

1. ``occlusion``: for every official test engine (the last 30-cycle window) of
   each dataset and each model (seed 42 by default), the occlusion top-k features.
   -> results/phase11/occlusion/<models>_seed<seed>.csv. Run ONE model per process
   on macOS: PyTorch and LightGBM each load OpenMP and crashed together
   (segmentation fault, 2026-11-10).
2. ``retrieve``: for each (dataset, model, engine), build the queries from THAT
   model's top sensors (Phase 9 query builder), retrieve the top-k chunks, and score:
   - tag_precision@k: share of retrieved chunks whose component_tags share a
     component with the top sensors (configs/sensor_to_component.yaml).
     SECONDARY evidence only: the same map also tags the chunks (limitation h).
   - sensor_hit@k: share of retrieved chunks whose sensor_tags contain at least
     one of the top sensors.
   - doc_type mix of the evidence.
   - evidence overlap between model pairs on the same engine (Jaccard of the
     retrieved sets): if it is high, the model choice barely changes the evidence.
   Per model: mean and 95% bootstrap CI over engines; paired model differences
   over the same engines. Also writes the ready-to-fill relevance-label file
   (40 stratified (query, chunk) pairs, rubric 0/1/2), which is the PRIMARY
   evidence once the user has labelled it.
   -> results/phase11/{axis3_per_engine.csv, axis3_summary.csv, axis3_paired.csv,
      axis3_overlap.csv, axis3_run.json}, data/knowledge_base/relevance_labels.csv

CLI:
  python -m engineiq.rag.axis3 occlusion [--seed 42] [--models ...]
  python -m engineiq.rag.axis3 retrieve [--embedder model|none]
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]
LABEL_RUBRIC = ("0 = irrelevant; 1 = related background but does not support a specific claim "
                "about this engine; 2 = directly relevant and enough to support a claim")


# ---------------------------------------------------------------- step 1
def occlusion_rows(predict, X_last: np.ndarray, units, y_raw, train_mean, feats, top_k: int,
                   meta: dict) -> list[dict]:
    from engineiq.evaluation.attribution import occlusion

    rows = []
    for i, unit in enumerate(units):
        pred, delta, _ = occlusion(predict, X_last[i], train_mean, feats, top_k)
        order = np.argsort(-np.abs(delta), kind="stable")[:top_k]
        for rank, j in enumerate(order, 1):
            rows.append({**meta, "unit": int(unit), "true_rul": float(y_raw[i]), "pred_rul": float(pred),
                         "rank": rank, "feature": feats[j], "delta_cycles": float(delta[j])})
    return rows


def _gbm_predictor(cfg, ds: str, seed: int):
    """Same as run_attribution._gbm_predictor, without importing PyTorch."""
    import joblib

    from engineiq.models.gbm import engineer_features

    point = joblib.load(Path(cfg.paths.models) / ds / "lightgbm" / str(seed) / "model.joblib")["point"]
    return lambda X: np.asarray(point.predict(engineer_features(X))).reshape(-1)


def run_occlusion(seed: int, models: list[str]) -> Path:
    from engineiq.config import load_settings
    from engineiq.data.prepare import prepare_dataset

    cfg = load_settings()
    top_k = int(cfg.attribution["top_k"])
    rows = []
    for ds in cfg.data.subsets:
        prep = prepare_dataset(ds, cfg, save=False)
        feats = list(prep.features)
        train_mean = prep.X_train.mean(axis=(0, 1))
        for name in models:
            if name == "lightgbm":
                predict = _gbm_predictor(cfg, ds, seed)
            else:
                from engineiq.evaluation.run_attribution import _neural_predictor as nn
                predict = nn(cfg, ds, name, seed, len(feats))
            rows += occlusion_rows(predict, prep.X_test, prep.test_units, np.asarray(prep.y_test_raw),
                                   train_mean, feats, top_k,
                                   {"dataset": ds, "model": name, "seed": seed})
            print(f"occlusion done {ds} {name} seed {seed}", flush=True)
    out = Path(cfg.paths.results) / "phase11" / "occlusion"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{'_'.join(models)}_seed{seed}.csv"
    pd.DataFrame(rows).to_csv(path, index=False, float_format="%.5f")
    print(f"wrote {path} ({len(rows)} rows)")
    return path


# ---------------------------------------------------------------- step 2
def load_component_map(path: str | Path) -> dict[str, str]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {s: v["component"] for s, v in data["sensors"].items()}


def score_engine(retrieved, top_sensors: list[str], comp_map: dict[str, str]) -> dict:
    comps = {comp_map[s] for s in top_sensors if s in comp_map}
    n = max(len(retrieved), 1)
    return {
        "tag_precision": sum(bool(comps & set(c.component_tags)) for c in retrieved) / n,
        "sensor_hit": sum(bool(set(top_sensors) & set(c.sensor_tags)) for c in retrieved) / n,
        "share_authored": sum(c.doc_type in ("synthesized_note", "sensor_reference", "project_note")
                              for c in retrieved) / n,
    }


def _ci(v: np.ndarray, idx: np.ndarray) -> tuple[float, float]:
    m = v[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(lo), float(hi)


def summarise(per: pd.DataFrame, n_boot: int, seed: int):
    metrics = ["tag_precision", "sensor_hit", "share_authored"]
    rng = np.random.default_rng(seed)
    summ, paired = [], []
    for ds, d in per.groupby("dataset"):
        units = sorted(d["unit"].unique())
        idx = rng.integers(0, len(units), size=(n_boot, len(units)))
        wide = {m: d.pivot(index="unit", columns="model", values=m).loc[units] for m in metrics}
        for metric, w in wide.items():
            for model in w.columns:
                v = w[model].to_numpy(float)
                lo, hi = _ci(v, idx)
                summ.append({"dataset": ds, "model": model, "metric": metric, "mean": v.mean(),
                             "ci_low": lo, "ci_high": hi, "n_engines": len(v)})
            for a, b in itertools.combinations(sorted(w.columns), 2):
                diff = (w[a] - w[b]).to_numpy(float)
                lo, hi = _ci(diff, idx)
                paired.append({"dataset": ds, "metric": metric, "a": a, "b": b, "mean_diff": diff.mean(),
                               "ci_low": lo, "ci_high": hi, "ci_excludes_zero": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(summ), pd.DataFrame(paired)


def overlap(per: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (ds, unit), d in per.groupby(["dataset", "unit"]):
        sets = {m: set(s.split()) for m, s in zip(d["model"], d["retrieved"], strict=True)}
        for a, b in itertools.combinations(sorted(sets), 2):
            rows.append({"dataset": ds, "unit": unit, "a": a, "b": b,
                         "jaccard": len(sets[a] & sets[b]) / len(sets[a] | sets[b])})
    o = pd.DataFrame(rows, columns=["dataset", "unit", "a", "b", "jaccard"])
    return o.groupby(["dataset", "a", "b"], as_index=False).agg(jaccard=("jaccard", "mean"))


def label_template(per: pd.DataFrame, by_id: dict, n_pairs: int = 40, seed: int = 42) -> pd.DataFrame:
    """Stratified: equal numbers per (dataset, model); one random retrieved chunk per engine."""
    rng = np.random.default_rng(seed)
    groups = list(per.groupby(["dataset", "model"]))
    per_group = max(1, n_pairs // len(groups))
    rows = []
    for (ds, model), d in groups:
        pick = d.iloc[rng.choice(len(d), size=min(per_group, len(d)), replace=False)]
        for _, r in pick.iterrows():
            cid = rng.choice(r["retrieved"].split())
            rows.append({"dataset": ds, "model": model, "unit": int(r["unit"]), "query": r["query"],
                         "chunk_id": cid, "chunk_text": by_id[cid].text[:600].replace("\n", " "),
                         "label_0_1_2": "", "notes": ""})
    return pd.DataFrame(rows)


def run_retrieve(embedder: str | None) -> None:
    from engineiq.config import load_settings
    from engineiq.evaluation.health import classify
    from engineiq.rag.query_builder import PredictionContext, build_queries, load_sensor_info
    from engineiq.rag.retrieve import load_retriever

    cfg = load_settings()
    rag = cfg.rag
    res = Path(cfg.paths.results) / "phase11"
    parts = sorted((res / "occlusion").glob("*.csv"))
    if not parts:
        raise FileNotFoundError("no occlusion files; run the occlusion step first")
    occ = pd.concat([pd.read_csv(p) for p in parts], ignore_index=True)
    occ = occ.drop_duplicates(["dataset", "model", "seed", "unit", "rank"], keep="last")
    retriever = load_retriever(rag, embedder)
    mode = "rrf" if embedder else "bm25"
    sensors = load_sensor_info(Path(rag["kb_dir"]) / "authored" / "sensor_reference.md")
    comp_map = load_component_map("configs/sensor_to_component.yaml")
    k = int(rag["retrieval"]["top_k"])
    rows = []
    for (ds, model, seed, unit), g in occ.groupby(["dataset", "model", "seed", "unit"], sort=True):
        g = g.sort_values("rank")
        pred = float(g["pred_rul"].iloc[0])
        top = list(zip(g["feature"], g["delta_cycles"].astype(float), strict=True))
        state = str(classify([pred], cfg.health["healthy_above"], cfg.health["critical_below"])[0])
        q = build_queries(PredictionContext(str(ds), pred, state, top), sensors)
        hits = retriever.retrieve(q.all, k, mode)
        top_sensors = [f for f, _ in top if f in sensors]
        rows.append({"dataset": ds, "model": model, "seed": int(str(seed)), "unit": int(str(unit)),
                     "pred_rul": pred, "health_state": state, "top_sensors": " ".join(top_sensors),
                     "query": q.main, "retrieved": " ".join(h.chunk_id for h in hits),
                     **score_engine([h.chunk for h in hits], top_sensors, comp_map)})
    per = pd.DataFrame(rows)
    out = res if embedder != "hashing" else res / "smoke_hashing"
    out.mkdir(parents=True, exist_ok=True)
    summ, paired = summarise(per, int(cfg.evaluation["bootstrap_resamples"]), int(cfg.seed))
    per.to_csv(out / "axis3_per_engine.csv", index=False, float_format="%.4f")
    summ.to_csv(out / "axis3_summary.csv", index=False, float_format="%.4f")
    paired.to_csv(out / "axis3_paired.csv", index=False, float_format="%.4f")
    overlap(per).to_csv(out / "axis3_overlap.csv", index=False, float_format="%.4f")
    (out / "axis3_run.json").write_text(json.dumps({
        "mode": mode, "embedder": retriever.embedder.name if retriever.has_dense else None,
        "n_rows": len(per), "top_k": k, "seeds": sorted(per["seed"].unique().tolist()),
        "note": "tag_precision is circular (same map tags chunks and queries' sensors); secondary only"},
        indent=2), encoding="utf-8")
    labels = Path(rag["kb_dir"]) / "relevance_labels.csv"
    if embedder and embedder != "hashing" and not labels.exists():
        label_template(per, retriever.by_id).to_csv(labels, index=False)
        print(f"wrote {labels} (rubric: {LABEL_RUBRIC})")
    print(summ.pivot_table(index=["dataset", "model"], columns="metric", values="mean").round(3))
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="step", required=True)
    o = sub.add_parser("occlusion")
    o.add_argument("--seed", type=int, default=42)
    o.add_argument("--models", nargs="+", default=MODELS)
    r = sub.add_parser("retrieve")
    r.add_argument("--embedder", choices=["model", "hashing", "none"], default="model")
    args = ap.parse_args()
    if args.step == "occlusion":
        run_occlusion(args.seed, args.models)
    else:
        run_retrieve(None if args.embedder == "none" else args.embedder)


if __name__ == "__main__":
    main()
