"""Phase 8: read the source register (data/knowledge_base/SOURCES.md)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from engineiq.rag.schema import Source

COLUMNS = ["doc_id", "title", "authors", "url", "license", "date_retrieved",
           "local_path", "doc_type", "redistribute", "included", "notes"]


def _yes(cell: str) -> bool:
    word = cell.strip().lower().split(",")[0].split()[0] if cell.strip() else ""
    if word not in {"yes", "no"}:
        raise ValueError(f"expected 'yes' or 'no' (optionally followed by a note), got {cell!r}")
    return word == "yes"


def read_sources(path: str | Path) -> list[Source]:
    """Parse the first Markdown table whose header starts with '| doc_id |'."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.strip().startswith("| doc_id |"))
    except StopIteration as exc:
        raise ValueError(f"no '| doc_id |' table in {path}") from exc
    rows: list[Source] = []
    for ln in lines[start + 2:]:
        if not ln.strip().startswith("|"):
            break
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != len(COLUMNS):
            raise ValueError(f"expected {len(COLUMNS)} cells, got {len(cells)}: {ln[:80]}")
        rec: dict[str, Any] = dict(zip(COLUMNS, cells, strict=True))
        rec["redistribute"] = _yes(rec["redistribute"])
        rec["included"] = _yes(rec["included"])
        rows.append(Source(**rec))
    ids = [r.doc_id for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate doc_id in SOURCES.md")
    return rows
