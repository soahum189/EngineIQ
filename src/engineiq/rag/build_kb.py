"""Phase 8: build the knowledge base from SOURCES.md.

Writes processed/chunks.jsonl (shareable documents) and processed/chunks_local.jsonl
(documents marked redistribute = no; git-ignored), plus results/phase8/kb_stats.json.
The build is deterministic: same inputs, byte-identical outputs (no timestamps).

Usage: python -m engineiq.rag.build_kb [--smoke]
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from engineiq.config import load_settings
from engineiq.rag.chunking import approx_tokens, chunk_blocks
from engineiq.rag.ingest import load_document
from engineiq.rag.schema import Chunk, sha256_text
from engineiq.rag.sources import read_sources
from engineiq.rag.tagging import component_tags, fault_mode_tags, sensor_tags

DEFAULTS: dict[str, Any] = {
    "kb_dir": "data/knowledge_base",
    "chunk_tokens": {"min": 300, "max": 450, "overlap": 50},
}


def build(kb_dir: Path, results_dir: Path, chunk_cfg: dict[str, int], root: Path = Path("."),
          smoke: bool = False) -> dict[str, Any]:
    sources = [s for s in read_sources(kb_dir / "SOURCES.md") if s.included]
    if smoke:
        sources = [s for s in sources if s.doc_type in {"sensor_reference", "project_note"}][:1]
    shared: list[Chunk] = []
    local: list[Chunk] = []
    for src in sorted(sources, key=lambda s: s.doc_id):
        path = root / src.local_path
        if not path.exists():
            raise FileNotFoundError(f"{src.doc_id}: {path} is listed in SOURCES.md but missing")
        drafts = chunk_blocks(load_document(path), chunk_cfg["min"], chunk_cfg["max"],
                              chunk_cfg["overlap"], approx_tokens)
        for i, d in enumerate(drafts):
            c = Chunk(
                chunk_id=f"{src.doc_id}-{i:04d}", doc_id=src.doc_id, title=src.title,
                source_url=src.url, license=src.license, page=d.page, section=d.section,
                doc_type=src.doc_type, text=d.text, n_tokens=d.n_tokens,
                text_sha256=sha256_text(d.text), component_tags=component_tags(d.text),
                sensor_tags=sensor_tags(d.text), fault_mode_tags=fault_mode_tags(d.text),
                local_only=not src.redistribute,
            )
            (local if c.local_only else shared).append(c)

    out = kb_dir / "processed"
    out.mkdir(parents=True, exist_ok=True)
    for name, chunks in (("chunks.jsonl", shared), ("chunks_local.jsonl", local)):
        with open(out / name, "w", encoding="utf-8", newline="\n") as f:
            for c in chunks:
                f.write(json.dumps(c.model_dump(), ensure_ascii=False, sort_keys=True) + "\n")

    all_chunks = shared + local
    tokens = [c.n_tokens for c in all_chunks]
    stats = {
        "documents": len(sources),
        "documents_local_only": sum(not s.redistribute for s in sources),
        "chunks": len(all_chunks), "chunks_shared": len(shared), "chunks_local_only": len(local),
        "chunks_per_document": dict(sorted(Counter(c.doc_id for c in all_chunks).items())),
        "tokens_min": min(tokens, default=0), "tokens_median": statistics.median(tokens) if tokens else 0,
        "tokens_max": max(tokens, default=0),
        "chunks_below_min_tokens": sum(t < chunk_cfg["min"] for t in tokens),
        "chunks_above_max_tokens": sum(t > chunk_cfg["max"] for t in tokens),
        "token_counter": "approx_tokens (1.3 x words and punctuation)",
        "chunk_tokens": chunk_cfg,
        "tag_coverage": {
            "component": sum(bool(c.component_tags) for c in all_chunks),
            "sensor": sum(bool(c.sensor_tags) for c in all_chunks),
            "fault_mode": sum(bool(c.fault_mode_tags) for c in all_chunks),
        },
        "chunks_without_doc_id": sum(not c.doc_id for c in all_chunks),
        "smoke": smoke,
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    name = "kb_stats_smoke.json" if smoke else "kb_stats.json"
    (results_dir / name).write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--smoke", action="store_true", help="build from one authored document only")
    args = ap.parse_args()
    cfg = load_settings()
    rag = {**DEFAULTS, **(cfg.rag or {})}
    chunk_cfg = {**DEFAULTS["chunk_tokens"], **rag.get("chunk_tokens", {})}
    stats = build(Path(rag["kb_dir"]), Path(cfg.paths.results) / "phase8", chunk_cfg, smoke=args.smoke)
    print(json.dumps(stats, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
