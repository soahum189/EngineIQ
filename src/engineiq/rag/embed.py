"""Phase 9: text embedders for dense retrieval.

Two implementations share one small interface (``encode_passages`` and
``encode_queries`` return L2-normalised float32 arrays, so an inner product is a
cosine similarity):

- ``SentenceTransformerEmbedder``: the real model (configured in
  ``rag.embedding_model``, default BAAI/bge-small-en-v1.5: MIT license,
  512-token input, 384 dimensions). Needs ``sentence-transformers`` and a one-time
  model download; imported lazily so the rest of the package works without it.
- ``HashingEmbedder``: deterministic feature hashing of word tokens. No download,
  no network. Used by the unit tests and as an offline smoke check only; its
  scores are NOT valid dense-retrieval results and are never reported as such.
"""
from __future__ import annotations

import hashlib
import itertools
import re
from typing import Protocol

import numpy as np

_WORD = re.compile(r"[a-z0-9_]+")


def l2_normalise(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.where(norm == 0, 1.0, norm)


class Embedder(Protocol):
    name: str

    def encode_passages(self, texts: list[str]) -> np.ndarray: ...

    def encode_queries(self, texts: list[str]) -> np.ndarray: ...


class HashingEmbedder:
    """Bag of hashed word unigrams and bigrams (test and smoke use only)."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim
        self.name = f"hashing-{dim}"

    def _one(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        toks = _WORD.findall(text.lower())
        for t in toks + [a + " " + b for a, b in itertools.pairwise(toks)]:
            h = int.from_bytes(hashlib.sha1(t.encode()).digest()[:8], "little")
            v[h % self.dim] += 1.0 if (h >> 63) == 0 else -1.0
        return v

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return l2_normalise(np.stack([self._one(t) for t in texts]))

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return self.encode_passages(texts)


class SentenceTransformerEmbedder:
    """Wrapper around a sentence-transformers model, CPU by default."""

    def __init__(self, model_name: str, query_prefix: str = "", device: str = "cpu",
                 batch_size: int = 32) -> None:
        from sentence_transformers import SentenceTransformer  # lazy: heavy import

        self.name = model_name
        self.query_prefix = query_prefix
        self.batch_size = batch_size
        self.model = SentenceTransformer(model_name, device=device)

    @property
    def max_seq_length(self) -> int:
        return int(self.model.max_seq_length)

    def token_counts(self, texts: list[str]) -> list[int]:
        """Exact word-piece counts with the model's own tokenizer (special tokens included)."""
        tok = self.model.tokenizer
        return [len(tok(t, add_special_tokens=True)["input_ids"]) for t in texts]

    def _encode(self, texts: list[str]) -> np.ndarray:
        emb = self.model.encode(texts, batch_size=self.batch_size, normalize_embeddings=True,
                                convert_to_numpy=True, show_progress_bar=False)
        return np.asarray(emb, dtype=np.float32)

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return self._encode([self.query_prefix + t for t in texts])


def make_embedder(rag_cfg: dict, kind: str | None = None) -> Embedder:
    """kind: "model" (default) or "hashing"."""
    kind = kind or "model"
    if kind == "hashing":
        return HashingEmbedder()
    if kind == "model":
        return SentenceTransformerEmbedder(
            rag_cfg["embedding_model"], rag_cfg.get("query_prefix", ""),
            batch_size=int(rag_cfg.get("embed_batch_size", 32)))
    raise ValueError(f"unknown embedder kind: {kind}")
