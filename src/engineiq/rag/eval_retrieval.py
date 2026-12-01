"""Phase 9: retrieval evaluation on the gold set.

Gold file (rag.gold_file), one JSON object per line:
  {"qid", "query", "relevant": [{"doc_id", "anchor"}], "status", "verified_by_human"}
Relevance is stored as (doc_id, anchor phrase), not as chunk ids, so it survives
re-chunking: every chunk of that document whose text contains the anchor
(case-insensitive, whitespace and quotes normalised) is relevant. An anchor that
matches no chunk is an error.

Metrics per mode (bm25, dense, rrf): Recall@1/3/5 (share of the relevant chunks
found in the top k), MRR (reciprocal rank of the first relevant chunk, 0 if none
in the top 20), nDCG@5 with binary gains. 95% bootstrap CIs over queries
(evaluation.bootstrap_resamples, seed). Paired differences RRF minus each single
retriever use the same resamples.

Outputs in results/phase9/: retrieval_metrics.csv, retrieval_paired.csv,
retrieval_per_query.csv, retrieval_run.json, and gold_review_pool.csv: every
chunk that some mode ranked in its top 5 but the gold set does not mark as
relevant (pooling, as in TREC). The human reviewer labels this pool, so missing
labels are filled for all retrievers alike instead of only for the ones Claude saw.
CLI: python -m engineiq.rag.eval_retrieval [--embedder model|hashing|none]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

from engineiq.rag.schema import Chunk

KS = (1, 3, 5)
DEPTH = 20


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def load_gold(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def resolve_relevant(gold: list[dict], chunks: list[Chunk]) -> dict[str, set[str]]:
    by_doc: dict[str, list[Chunk]] = {}
    for c in chunks:
        by_doc.setdefault(c.doc_id, []).append(c)
    out: dict[str, set[str]] = {}
    for g in gold:
        rel: set[str] = set()
        for r in g["relevant"]:
            hits = {c.chunk_id for c in by_doc.get(r["doc_id"], [])
                    if _norm(r["anchor"]) in _norm(c.text)}
            if not hits:
                raise ValueError(f"{g['qid']}: anchor not found in {r['doc_id']}: {r['anchor']!r}")
            rel |= hits
        out[g["qid"]] = rel
    return out


def metrics_for(ranked: list[str], relevant: set[str]) -> dict[str, float]:
    m = {f"recall@{k}": len(set(ranked[:k]) & relevant) / len(relevant) for k in KS}
    first = next((i for i, c in enumerate(ranked[:DEPTH], start=1) if c in relevant), None)
    m["mrr"] = 1.0 / first if first else 0.0
    dcg = sum(1.0 / math.log2(i + 1) for i, c in enumerate(ranked[:5], start=1) if c in relevant)
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, min(5, len(relevant)) + 1))
    m["ndcg@5"] = dcg / idcg
    return m


def bootstrap_ci(values: np.ndarray, idx: np.ndarray) -> tuple[float, float]:
    means = values[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def evaluate(retriever, gold: list[dict], modes: list[str], n_boot: int, seed: int):
    relevant = resolve_relevant(gold, retriever.chunks)
    rows = []
    for mode in modes:
        for g in gold:
            ranked = [r.chunk_id for r in retriever.retrieve(g["query"], DEPTH, mode)]
            rows.append({"mode": mode, "qid": g["qid"], "n_relevant": len(relevant[g["qid"]]),
                         "top5": " ".join(ranked[:5]), **metrics_for(ranked, relevant[g["qid"]])})
    per_q = pd.DataFrame(rows)
    names = [c for c in per_q.columns if c.startswith(("recall", "mrr", "ndcg"))]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(gold), size=(n_boot, len(gold)))
    summ, paired = [], []
    for mode in modes:
        sub = per_q[per_q["mode"] == mode].sort_values("qid")
        for name in names:
            v = sub[name].to_numpy(float)
            lo, hi = bootstrap_ci(v, idx)
            summ.append({"mode": mode, "metric": name, "mean": v.mean(), "ci_low": lo, "ci_high": hi,
                         "n_queries": len(v)})
    if "rrf" in modes:
        base = per_q[per_q["mode"] == "rrf"].sort_values("qid")
        for other in [m for m in modes if m != "rrf"]:
            o = per_q[per_q["mode"] == other].sort_values("qid")
            for name in names:
                d = base[name].to_numpy(float) - o[name].to_numpy(float)
                lo, hi = bootstrap_ci(d, idx)
                paired.append({"comparison": f"rrf_minus_{other}", "metric": name, "mean_diff": d.mean(),
                               "ci_low": lo, "ci_high": hi,
                               "ci_excludes_zero": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(summ), pd.DataFrame(paired), per_q


def review_pool(per_q: pd.DataFrame, gold: list[dict], relevant: dict[str, set[str]],
                chunks: list[Chunk]) -> pd.DataFrame:
    text = {c.chunk_id: c.text for c in chunks}
    query = {g["qid"]: g["query"] for g in gold}
    rows = []
    for qid_key, g in per_q.groupby("qid", sort=True):
        qid = str(qid_key)
        found: dict[str, list[str]] = {}
        for mode, top5 in zip(g["mode"], g["top5"], strict=True):
            for cid in top5.split():
                if cid not in relevant[qid]:
                    found.setdefault(cid, []).append(mode)
        rows += [{"qid": qid, "query": query[qid], "chunk_id": cid, "found_by": "+".join(m),
                  "text_start": text[cid][:300].replace("\n", " "), "relevant_yes_no": ""}
                 for cid, m in sorted(found.items())]
    return pd.DataFrame(rows)


def main() -> None:
    from engineiq.config import load_settings
    from engineiq.rag.retrieve import load_retriever

    ap = argparse.ArgumentParser(description="Evaluate retrieval on the gold set.")
    ap.add_argument("--embedder", choices=["model", "hashing", "none"], default="model")
    args = ap.parse_args()
    cfg = load_settings()
    rag = cfg.rag
    kind = None if args.embedder == "none" else args.embedder
    retriever = load_retriever(rag, kind)
    modes = ["bm25"] if kind is None else ["bm25", "dense", "rrf"]
    gold = load_gold(rag["gold_file"])
    summ, paired, per_q = evaluate(retriever, gold, modes, int(cfg.evaluation["bootstrap_resamples"]),
                                   int(cfg.seed))
    out = Path(cfg.paths.results) / "phase9"
    if kind == "hashing":
        out = out / "smoke_hashing"  # never reported: the hashing embedder is not a real model
    out.mkdir(parents=True, exist_ok=True)
    summ.to_csv(out / "retrieval_metrics.csv", index=False, float_format="%.4f")
    paired.to_csv(out / "retrieval_paired.csv", index=False, float_format="%.4f")
    per_q.to_csv(out / "retrieval_per_query.csv", index=False, float_format="%.4f")
    dense = retriever.dense
    run = {"embedder": retriever.embedder.name if retriever.has_dense else None,
           "dense_backend": dense.backend if dense is not None else None,
           "modes": modes, "n_queries": len(gold), "n_chunks": len(retriever.chunks),
           "gold_verified_by_human": sum(bool(g.get("verified_by_human")) for g in gold),
           "retrieval": rag.get("retrieval"), "bootstrap_resamples": cfg.evaluation["bootstrap_resamples"],
           "seed": cfg.seed}
    (out / "retrieval_run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    review_pool(per_q, gold, resolve_relevant(gold, retriever.chunks), retriever.chunks).to_csv(
        out / "gold_review_pool.csv", index=False)
    pivot = summ.pivot(index="metric", columns="mode", values="mean")
    print(pivot.round(3).to_string())
    if len(paired):
        print(paired.round(3).to_string(index=False))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
