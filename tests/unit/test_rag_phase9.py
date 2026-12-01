"""Phase 9 unit tests: retrieval, fusion, query builder, evaluation. No network."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from engineiq.rag.embed import HashingEmbedder, l2_normalise
from engineiq.rag.eval_retrieval import metrics_for, resolve_relevant
from engineiq.rag.index import BM25Index, DenseIndex, build_dense, load_chunks, load_dense, tokenize
from engineiq.rag.query_builder import PredictionContext, build_queries, load_sensor_info
from engineiq.rag.retrieve import Retriever, rrf_fuse
from engineiq.rag.schema import Chunk

ROOT = Path(__file__).resolve().parents[2]
SENSOR_REF = ROOT / "data/knowledge_base/authored/sensor_reference.md"


def _chunk(i: int, text: str, doc: str = "toy_doc") -> Chunk:
    import hashlib

    return Chunk(chunk_id=f"{doc}-{i:04d}", doc_id=doc, title="Toy", source_url="(test)",
                 license="test", page=None, section=None, doc_type="paper", text=text,
                 n_tokens=len(text.split()), text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                 local_only=False)


TEXTS = [
    "The HPC outlet static pressure Ps30 rises as the compressor degrades.",
    "Fan speed Nf and corrected fan speed NRf are controlled by the fan-speed controller.",
    "Late predictions are penalized more heavily than early predictions by the score.",
    "Bypass ratio BPR falls in one group of FD003 engines.",
]


@pytest.fixture()
def toy_kb(tmp_path: Path) -> Path:
    proc = tmp_path / "processed"
    proc.mkdir()
    with open(proc / "chunks.jsonl", "w") as f:
        f.writelines(_chunk(i, t).model_dump_json() + "\n" for i, t in enumerate(TEXTS))
    return tmp_path


# ---------------------------------------------------------------- fusion
def test_rrf_toy_rankings():
    fused = rrf_fuse([["a", "b", "c"], ["b", "a", "d"]], k=60)
    s = dict(fused)
    assert s["a"] == pytest.approx(1 / 61 + 1 / 62) and s["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert [c for c, _ in fused][:2] == ["a", "b"]           # exact tie broken by best rank, then id
    assert s["c"] == pytest.approx(1 / 63) and s["d"] == pytest.approx(1 / 63)
    assert [c for c, _ in fused][2:] == ["c", "d"]


def test_rrf_single_list_keeps_order_and_k_matters():
    assert [c for c, _ in rrf_fuse([["x", "y", "z"]])] == ["x", "y", "z"]
    near = dict(rrf_fuse([["a", "b"], ["b"]], k=0))
    assert near["b"] > near["a"]                              # 1/2 + 1/1 > 1/1
    with pytest.raises(ValueError):
        rrf_fuse([["a"]], k=-1)


# ---------------------------------------------------------------- tokenizer and BM25
def test_tokenizer_keeps_sensor_symbols():
    toks = tokenize("Ps30, T24 and s11 (NRc) in FD003; the htBleed")
    assert {"ps30", "t24", "s11", "nrc", "fd003", "htbleed"} <= set(toks)
    assert "the" not in toks and "and" not in toks


def test_bm25_ranks_matching_chunk_first():
    idx = BM25Index(TEXTS)
    hits = idx.search("why are late predictions penalized", 3)
    assert hits[0][0] == 2 and all(s > 0 for _, s in hits)
    assert idx.search("the and of", 3) == []                  # only stop words
    assert idx.search("Ps30", 5)[0][0] == 0


# ---------------------------------------------------------------- dense
def test_hashing_embedder_deterministic_and_normalised():
    e = HashingEmbedder(64)
    a, b = e.encode_passages(TEXTS), e.encode_passages(TEXTS)
    assert np.array_equal(a, b) and a.shape == (4, 64) and a.dtype == np.float32
    assert np.allclose(np.linalg.norm(a, axis=1), 1.0)
    assert np.allclose(l2_normalise(np.zeros((1, 3))), 0.0)  # zero vector stays zero, no NaN


def test_dense_numpy_matches_brute_force():
    rng = np.random.default_rng(0)
    emb = l2_normalise(rng.normal(size=(30, 16)))
    q = l2_normalise(rng.normal(size=(1, 16)))[0]
    np_hits = DenseIndex(emb, use_faiss=False).search(q, 5)
    assert [i for i, _ in np_hits] == list(np.argsort(-(emb @ q))[:5])


def test_faiss_agrees_with_numpy_in_a_separate_process():
    """FAISS runs in its own process: on macOS, FAISS and PyTorch in one process can
    crash (OpenMP clash), and pytest loads torch for the other test files."""
    import subprocess
    import sys

    pytest.importorskip("faiss")
    code = (
        "import numpy as np\n"
        "from engineiq.rag.embed import l2_normalise\n"
        "from engineiq.rag.index import DenseIndex\n"
        "rng = np.random.default_rng(0)\n"
        "emb = l2_normalise(rng.normal(size=(30, 16))); q = l2_normalise(rng.normal(size=(1, 16)))[0]\n"
        "a = DenseIndex(emb, use_faiss=True); b = DenseIndex(emb, use_faiss=False)\n"
        "assert a.backend == 'faiss.IndexFlatIP'\n"
        "assert [i for i, _ in a.search(q, 5)] == [i for i, _ in b.search(q, 5)]\n"
        "print('ok')\n")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120, check=False,
                       env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")})
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr[-500:]


def test_backend_resolution():
    from engineiq.rag.index import resolve_backend

    assert resolve_backend("numpy") == "numpy" and resolve_backend("faiss") == "faiss"
    assert resolve_backend("auto") in ("numpy", "faiss")
    with pytest.raises(ValueError):
        resolve_backend("gpu")


def test_index_round_trip_and_stale_detection(toy_kb: Path):
    meta = build_dense(toy_kb, HashingEmbedder(32))
    assert meta["n_chunks"] == 4 and meta["valid_for_reporting"] is False
    from engineiq.rag.index import chunks_fingerprint

    chunks = load_chunks(toy_kb)
    dense, meta2 = load_dense(toy_kb, chunks, chunks_fingerprint(toy_kb))
    assert meta2["chunk_ids"] == [c.chunk_id for c in chunks] and len(dense.emb) == 4
    with open(toy_kb / "processed/chunks.jsonl", "a") as f:   # chunks change -> index is stale
        f.write(_chunk(9, "new text about T50").model_dump_json() + "\n")
    with pytest.raises(ValueError, match="stale"):
        load_dense(toy_kb, load_chunks(toy_kb), chunks_fingerprint(toy_kb))


# ---------------------------------------------------------------- retriever
def test_retriever_shapes_modes_and_subqueries(toy_kb: Path):
    chunks = load_chunks(toy_kb)
    emb = HashingEmbedder(64)
    r = Retriever(chunks, DenseIndex(emb.encode_passages([c.text for c in chunks])), emb,
                  rrf_k=60, dense_candidates=4, bm25_candidates=4)
    for mode in ("rrf", "bm25", "dense"):
        out = r.retrieve("late predictions penalized", k=2, mode=mode)
        assert 1 <= len(out) <= 2 and len({x.chunk_id for x in out}) == len(out)
        assert all(out[i].score >= out[i + 1].score for i in range(len(out) - 1))
    top = r.retrieve("late predictions penalized", k=1)[0]
    assert top.chunk_id == "toy_doc-0002" and top.bm25_rank == 1
    multi = r.retrieve(["Ps30 pressure", "bypass ratio BPR"], k=4, mode="bm25")
    assert {"toy_doc-0000", "toy_doc-0003"} <= {x.chunk_id for x in multi}
    assert r.retrieve("Ps30", k=2) == r.retrieve("Ps30", k=2)  # deterministic
    with pytest.raises(ValueError):
        r.retrieve("  ")
    bm_only = Retriever(chunks)
    with pytest.raises(RuntimeError):
        bm_only.retrieve("Ps30", mode="rrf")


# ---------------------------------------------------------------- query builder
def test_sensor_reference_parses_all_21():
    info = load_sensor_info(SENSOR_REF)
    assert len(info) == 21 and info["s11"].symbol == "Ps30" and info["s15"].symbol == "BPR"
    assert info["s21"].phrase == "LPT coolant bleed (W32)"          # acronym kept
    assert info["s11"].phrase.startswith("static pressure")


def test_query_builder_deterministic_and_dataset_level_fault_context():
    info = load_sensor_info(SENSOR_REF)
    ctx = PredictionContext("FD003", 18.4, "Critical", [("s11", 6.4), ("op1", 0.1), ("s15", -2.0)])
    q1, q2 = build_queries(ctx, info), build_queries(ctx, info)
    assert q1 == q2
    assert "(Ps30)" in q1.main and "(BPR)" in q1.main and "18 cycles" in q1.main
    assert "op1" not in q1.main and len(q1.sub) == 2          # operating settings are skipped
    assert "fan degradation" in q1.main and "Component" not in q1.main
    fd1 = build_queries(PredictionContext("FD001", 90, "Warning", [("s4", 1.0)]), info)
    assert "fan degradation" not in fd1.main
    with pytest.raises(ValueError):
        build_queries(PredictionContext("FD001", 90, "Warning", [("s99", 1.0)]), info)


# ---------------------------------------------------------------- evaluation
def test_metrics_on_toy_ranking():
    m = metrics_for(["a", "x", "b", "y", "z"], {"a", "b"})
    assert m["recall@1"] == 0.5 and m["recall@3"] == 1.0 and m["mrr"] == 1.0
    ideal = 1 + 1 / np.log2(3)
    assert m["ndcg@5"] == pytest.approx((1 + 1 / np.log2(4)) / ideal)
    none = metrics_for(["x", "y"], {"a"})
    assert none["mrr"] == 0.0 and none["ndcg@5"] == 0.0


def test_gold_anchor_resolution(toy_kb: Path):
    chunks = load_chunks(toy_kb)
    gold = [{"qid": "g1", "relevant": [{"doc_id": "toy_doc", "anchor": "LATE  predictions"}]}]
    assert resolve_relevant(gold, chunks) == {"g1": {"toy_doc-0002"}}
    with pytest.raises(ValueError, match="anchor not found"):
        resolve_relevant([{"qid": "g2", "relevant": [{"doc_id": "toy_doc", "anchor": "nope"}]}], chunks)


def test_project_gold_file_is_well_formed():
    lines = (ROOT / "data/knowledge_base/gold_retrieval.jsonl").read_text().splitlines()
    gold = [json.loads(x) for x in lines if x.strip()]
    assert len(gold) >= 15 and len({g["qid"] for g in gold}) == len(gold)
    assert all(g["relevant"] and g["query"].strip() for g in gold)


def test_example_contexts_from_phase7_rows():
    import pandas as pd

    from engineiq.rag.example_retrievals import contexts

    rows = pd.DataFrame({
        "dataset": "FD003", "model": "lstm", "seed": 42, "example": "lowest_rul", "test_unit": 54,
        "true_rul": 12.0, "pred_rul": 14.5, "rank": [2, 1, 3, 4], "feature": ["s7", "s11", "s15", "s4"],
        "kind": "sensor", "delta_cycles": [2.0, 5.0, -1.0, 0.5], "in_top_k": True})
    (meta, ctx), = list(contexts(rows, 3, 100.0, 30.0))
    assert meta["test_unit"] == 54 and ctx.health_state == "Critical"
    assert [f for f, _ in ctx.top_sensors] == ["s11", "s7", "s15"]  # ordered by rank, cut at top_k
