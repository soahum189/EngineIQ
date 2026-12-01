"""Phase 9: run the query builder and retriever on the saved Phase 7 examples.

For each (dataset, model, example) in results/phase7/local_examples.csv (seed 42;
lowest, mid-life and highest predicted RUL), take the predicted RUL, its health
state and the top-k occlusion sensors, build the queries and retrieve the top-k
chunks. This is the exact input Phase 10 will hand to the LLM.

Output: results/phase9/example_retrievals.jsonl (one line per example).
CLI: python -m engineiq.rag.example_retrievals [--embedder model|hashing|none]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from engineiq.evaluation.health import classify
from engineiq.rag.query_builder import PredictionContext, build_queries, load_sensor_info


def contexts(examples: pd.DataFrame, top_k: int, healthy_above: float, critical_below: float):
    for (ds, model, seed, ex), g in examples.groupby(["dataset", "model", "seed", "example"], sort=True):
        g = g.sort_values("rank")
        pred = float(g["pred_rul"].iloc[0])
        top = [(f, float(d)) for f, d in zip(g["feature"], g["delta_cycles"], strict=True)][:top_k]
        state = str(classify([pred], healthy_above, critical_below)[0])
        ds, seed = str(ds), int(str(seed))
        yield ({"dataset": ds, "model": model, "seed": seed, "example": ex,
                "test_unit": int(g["test_unit"].iloc[0]), "true_rul": float(g["true_rul"].iloc[0])},
               PredictionContext(ds, pred, state, top))


def main() -> None:
    from engineiq.config import load_settings
    from engineiq.rag.retrieve import load_retriever

    ap = argparse.ArgumentParser()
    ap.add_argument("--embedder", choices=["model", "hashing", "none"], default="model")
    args = ap.parse_args()
    cfg = load_settings()
    rag = cfg.rag
    kind = None if args.embedder == "none" else args.embedder
    mode = "bm25" if kind is None else "rrf"
    retriever = load_retriever(rag, kind)
    sensors = load_sensor_info(Path(rag["kb_dir"]) / "authored" / "sensor_reference.md")
    ex = pd.read_csv(Path(cfg.paths.results) / "phase7" / "local_examples.csv")
    k = int(rag["retrieval"]["top_k"])
    out_dir = Path(cfg.paths.results) / "phase9"
    if kind == "hashing":
        out_dir = out_dir / "smoke_hashing"
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(out_dir / "example_retrievals.jsonl", "w", encoding="utf-8") as f:
        for meta, ctx in contexts(ex, int(cfg.attribution["top_k"]),
                                  cfg.health["healthy_above"], cfg.health["critical_below"]):
            q = build_queries(ctx, sensors)
            hits = retriever.retrieve(q.all, k, mode)
            f.write(json.dumps({**meta, "predicted_rul": round(ctx.predicted_rul, 2),
                                "health_state": ctx.health_state, "top_sensors": ctx.top_sensors,
                                "mode": mode, "queries": q.all,
                                "retrieved": [{"chunk_id": h.chunk_id, "score": round(h.score, 5),
                                               "dense_rank": h.dense_rank, "bm25_rank": h.bm25_rank}
                                              for h in hits]}) + "\n")
            n += 1
    print(f"wrote {n} examples to {out_dir / 'example_retrievals.jsonl'} (mode {mode})")


if __name__ == "__main__":
    main()
