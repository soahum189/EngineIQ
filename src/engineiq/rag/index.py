"""Phase 9: sparse (BM25) and dense (exact inner-product) indexes over the chunks.

- Chunks come from ``processed/chunks.jsonl`` plus, when present on this machine,
  ``processed/chunks_local.jsonl`` (local-use-only sources, option B).
- BM25 uses ``rank_bm25.BM25Okapi`` and a tokenizer that keeps sensor symbols
  and ids (Ps30, T24, s11, NRc, htBleed, FD003) as single tokens.
- The dense index is exact search over L2-normalised embeddings: FAISS
  ``IndexFlatIP`` when ``faiss`` imports, otherwise the same computation in numpy
  (identical ranking; recorded in the index metadata). With a few hundred chunks
  approximate search would bring nothing.
- Only the embeddings are persisted (``index/embeddings.npy`` + ``index/meta.json``);
  the FAISS index is rebuilt from them at load time in milliseconds. The metadata
  records the embedding model, the chunk ids in order and a hash of the chunk
  files, so a stale index is detected instead of silently used.

CLI: python -m engineiq.rag.index [--embedder model|hashing]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

from engineiq.rag.schema import Chunk

CHUNK_FILES = ("chunks.jsonl", "chunks_local.jsonl")
STOPWORDS = frozenset(
    ["a", "an", "and", "are", "as", "at", "be", "been", "by", "can", "do", "does", "for", "from", "has", "have", "how", "if", "in", "into", "is", "it", "its", "of", "on", "or", "that", "the", "their", "there", "these", "this", "those", "to", "was", "were", "what", "when", "where", "which", "while", "who", "why", "will", "with"]
)
_TOKEN = re.compile(r"[a-z0-9_]+")


# ---------------------------------------------------------------- chunks
def chunk_files(kb_dir: str | Path, include_local: bool = True) -> list[Path]:
    proc = Path(kb_dir) / "processed"
    names = CHUNK_FILES if include_local else CHUNK_FILES[:1]
    return [proc / n for n in names if (proc / n).exists()]


def load_chunks(kb_dir: str | Path, include_local: bool = True) -> list[Chunk]:
    files = chunk_files(kb_dir, include_local)
    if not files:
        raise FileNotFoundError(f"no chunk files under {kb_dir}/processed; run build_kb first")
    chunks = [Chunk(**json.loads(line)) for f in files for line in f.read_text(encoding="utf-8").splitlines() if line]
    ids = [c.chunk_id for c in chunks]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate chunk_id across chunk files")
    return chunks


def chunks_fingerprint(kb_dir: str | Path, include_local: bool = True) -> str:
    h = hashlib.sha256()
    for f in chunk_files(kb_dir, include_local):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def passage_text(c: Chunk) -> str:
    """What is indexed: title, section (if any) and the chunk text."""
    return "\n".join(x for x in (c.title, c.section, c.text) if x)


# ---------------------------------------------------------------- BM25
def tokenize(text: str) -> list[str]:
    """Lowercase word tokens; letters+digits stay together (ps30, t24, s11, fd003)."""
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25Index:
    def __init__(self, texts: list[str]) -> None:
        from rank_bm25 import BM25Okapi

        self.n = len(texts)
        self._bm25 = BM25Okapi([tokenize(t) for t in texts])

    def search(self, query: str, n: int) -> list[tuple[int, float]]:
        """Top-n (row, score), best first; rows with a zero score are not returned.
        Ties are broken by row number so the order is deterministic."""
        q = tokenize(query)
        if not q:
            return []
        scores = np.asarray(self._bm25.get_scores(q), dtype=float)
        order = np.lexsort((np.arange(self.n), -scores))
        return [(int(i), float(scores[i])) for i in order[:n] if scores[i] > 0]


# ---------------------------------------------------------------- dense
def resolve_backend(backend: str = "auto") -> str:
    """auto = FAISS, except on macOS, where FAISS and PyTorch each load their own
    OpenMP runtime and the process can crash (seen on the user's Mac on
    2026-11-10: segmentation fault in eval_retrieval). Exact numpy search gives
    the same ranking, so nothing is lost at this corpus size."""
    if backend not in ("auto", "faiss", "numpy"):
        raise ValueError(f"unknown dense backend: {backend}")
    if backend == "auto":
        return "numpy" if sys.platform == "darwin" else "faiss"
    return backend


class DenseIndex:
    def __init__(self, embeddings: np.ndarray, use_faiss: bool = True) -> None:
        self.emb = np.ascontiguousarray(embeddings, dtype=np.float32)
        self.backend = "numpy"
        self._faiss = None
        if use_faiss:
            try:
                import faiss

                idx = faiss.IndexFlatIP(self.emb.shape[1])
                idx.add(self.emb)
                self._faiss, self.backend = idx, "faiss.IndexFlatIP"
            except ImportError:
                pass

    def search(self, qvec: np.ndarray, n: int) -> list[tuple[int, float]]:
        q = np.ascontiguousarray(np.asarray(qvec, dtype=np.float32).reshape(1, -1))
        n = min(n, len(self.emb))
        if self._faiss is not None:
            scores, rows = self._faiss.search(q, n)
            pairs = [(int(r), float(s)) for r, s in zip(rows[0], scores[0], strict=True) if r >= 0]
        else:
            s = self.emb @ q[0]
            order = np.lexsort((np.arange(len(s)), -s))[:n]
            pairs = [(int(i), float(s[i])) for i in order]
        # deterministic tie-break by row (FAISS order on exact ties is not guaranteed)
        return sorted(pairs, key=lambda p: (-round(p[1], 6), p[0]))


def index_dir(kb_dir: str | Path) -> Path:
    return Path(kb_dir) / "index"


def save_dense(kb_dir: str | Path, emb: np.ndarray, meta: dict) -> None:
    d = index_dir(kb_dir)
    d.mkdir(parents=True, exist_ok=True)
    np.save(d / "embeddings.npy", emb.astype(np.float32))
    (d / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")


def load_dense(kb_dir: str | Path, chunks: list[Chunk], fingerprint: str,
               backend: str = "auto") -> tuple[DenseIndex, dict]:
    d = index_dir(kb_dir)
    if not (d / "embeddings.npy").exists():
        raise FileNotFoundError(f"no dense index in {d}; run python -m engineiq.rag.index")
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    if meta["chunk_ids"] != [c.chunk_id for c in chunks] or meta["chunks_sha256"] != fingerprint:
        raise ValueError("dense index is stale (chunks changed); rerun python -m engineiq.rag.index")
    return DenseIndex(np.load(d / "embeddings.npy"), resolve_backend(backend) == "faiss"), meta


def build_dense(kb_dir: str | Path, embedder, include_local: bool = True) -> dict:
    chunks = load_chunks(kb_dir, include_local)
    texts = [passage_text(c) for c in chunks]
    emb = embedder.encode_passages(texts)
    meta = {
        "embedder": embedder.name,
        "dim": int(emb.shape[1]),
        "n_chunks": len(chunks),
        "chunk_ids": [c.chunk_id for c in chunks],
        "chunks_sha256": chunks_fingerprint(kb_dir, include_local),
        "include_local": include_local,
        "valid_for_reporting": not embedder.name.startswith("hashing"),
    }
    if hasattr(embedder, "token_counts"):
        counts = embedder.token_counts(texts)
        limit = embedder.max_seq_length
        meta["model_tokens"] = {"max": max(counts), "median": float(np.median(counts)),
                                "limit": limit, "n_truncated": int(sum(c > limit for c in counts))}
    save_dense(kb_dir, emb, meta)
    return meta


def main() -> None:
    from engineiq.config import load_settings
    from engineiq.rag.embed import make_embedder

    ap = argparse.ArgumentParser(description="Build the dense retrieval index.")
    ap.add_argument("--embedder", choices=["model", "hashing"], default="model")
    args = ap.parse_args()
    rag = load_settings().rag
    meta = build_dense(rag["kb_dir"], make_embedder(rag, args.embedder))
    meta.pop("chunk_ids")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
