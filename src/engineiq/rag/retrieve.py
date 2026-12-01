"""Phase 9: hybrid retrieval with Reciprocal Rank Fusion (RRF).

score(d) = sum over ranked lists of 1 / (k + rank_d), ranks start at 1, k = 60
(rag.retrieval.rrf_k). Each retriever contributes its top-N candidates
(dense_candidates / bm25_candidates, about 20); the fused top-k (about 5) is
returned. A query may also be a list of sub-queries (for example one per top
sensor): every sub-query adds its own dense and BM25 lists to the same fusion.

Ties in the fused score are broken by the best single rank, then by chunk_id,
so the output is deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from engineiq.rag.index import (
    BM25Index,
    DenseIndex,
    chunks_fingerprint,
    load_chunks,
    load_dense,
    passage_text,
)
from engineiq.rag.schema import Chunk

MODES = ("rrf", "bm25", "dense")


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Fuse ranked id lists (best first). Returns (id, score), best first."""
    if k < 0:
        raise ValueError("rrf k must be >= 0")
    score: dict[str, float] = {}
    best: dict[str, int] = {}
    for ranking in rankings:
        for r, cid in enumerate(ranking, start=1):
            score[cid] = score.get(cid, 0.0) + 1.0 / (k + r)
            best[cid] = min(best.get(cid, r), r)
    return sorted(score.items(), key=lambda kv: (-kv[1], best[kv[0]], kv[0]))


@dataclass
class RetrievedChunk:
    chunk_id: str
    score: float  # RRF score when lists were fused, else the single retriever's own score
    dense_rank: int | None          # best rank over sub-queries; None = not in the candidates
    bm25_rank: int | None
    chunk: Chunk = field(repr=False)


class Retriever:
    def __init__(self, chunks: list[Chunk], dense: DenseIndex | None = None, embedder=None,
                 rrf_k: int = 60, dense_candidates: int = 20, bm25_candidates: int = 20) -> None:
        if (dense is None) != (embedder is None):
            raise ValueError("pass both a dense index and its embedder, or neither")
        self.chunks = chunks
        self.ids = [c.chunk_id for c in chunks]
        self.by_id = dict(zip(self.ids, chunks, strict=True))
        self.bm25 = BM25Index([passage_text(c) for c in chunks])
        self.dense, self.embedder = dense, embedder
        self.rrf_k, self.n_dense, self.n_bm25 = rrf_k, dense_candidates, bm25_candidates

    @property
    def has_dense(self) -> bool:
        return self.dense is not None

    def _lists(self, queries: list[str], mode: str) -> tuple[list[list[str]], list[list[str]], dict]:
        dense_lists: list[list[str]] = []
        bm25_lists: list[list[str]] = []
        raw: dict[str, float] = {}
        if mode in ("rrf", "dense"):
            if self.dense is None or self.embedder is None:
                raise RuntimeError("dense index not loaded; build it or use mode='bm25'")
            qv = self.embedder.encode_queries(queries)
            for v in qv:
                hits = self.dense.search(v, self.n_dense)
                dense_lists.append([self.ids[i] for i, _ in hits])
                for i, s in hits:
                    raw[self.ids[i]] = max(raw.get(self.ids[i], float("-inf")), s)
        if mode in ("rrf", "bm25"):
            for q in queries:
                hits = self.bm25.search(q, self.n_bm25)
                bm25_lists.append([self.ids[i] for i, _ in hits])
                for i, s in hits:
                    if mode == "bm25":
                        raw[self.ids[i]] = max(raw.get(self.ids[i], float("-inf")), s)
        return dense_lists, bm25_lists, raw

    def retrieve(self, query: str | list[str], k: int = 5, mode: str = "rrf") -> list[RetrievedChunk]:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        queries = [query] if isinstance(query, str) else list(query)
        if not queries or not all(q.strip() for q in queries):
            raise ValueError("empty query")
        dense_lists, bm25_lists, raw = self._lists(queries, mode)

        def best_rank(lists: list[list[str]], cid: str) -> int | None:
            ranks = [lst.index(cid) + 1 for lst in lists if cid in lst]
            return min(ranks) if ranks else None

        if mode == "rrf" or len(queries) > 1:
            # several lists (two retrievers and/or several sub-queries): fuse by RRF
            fused = rrf_fuse(dense_lists + bm25_lists, self.rrf_k)
        else:
            lists = dense_lists or bm25_lists
            fused = [(cid, raw[cid]) for cid in lists[0]]
        return [RetrievedChunk(cid, float(s), best_rank(dense_lists, cid), best_rank(bm25_lists, cid),
                               self.by_id[cid]) for cid, s in fused[:k]]


def load_retriever(rag_cfg: dict, embedder_kind: str | None = "model",
                   include_local: bool = True) -> Retriever:
    """Load chunks and indexes. embedder_kind=None gives a BM25-only retriever."""
    kb = Path(rag_cfg["kb_dir"])
    chunks = load_chunks(kb, include_local)
    r = rag_cfg.get("retrieval", {})
    dense = embedder = None
    if embedder_kind is not None:
        from engineiq.rag.embed import make_embedder

        dense, meta = load_dense(kb, chunks, chunks_fingerprint(kb, include_local),
                                 r.get("dense_backend", "auto"))
        embedder = make_embedder(rag_cfg, embedder_kind)
        if meta["embedder"] != embedder.name:
            raise ValueError(f"index was built with {meta['embedder']}, not {embedder.name}")
    return Retriever(chunks, dense, embedder, int(r.get("rrf_k", 60)),
                     int(r.get("dense_candidates", 20)), int(r.get("bm25_candidates", 20)))
