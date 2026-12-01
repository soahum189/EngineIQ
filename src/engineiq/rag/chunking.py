"""Phase 8: split a document's blocks into overlapping chunks of bounded token length.

Order of splitting: section headings, then paragraphs, then sentences, then words.
A chunk never crosses a document boundary, and no overlap is carried across a heading.
"""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

from engineiq.rag.ingest import Block

TokenCounter = Callable[[str], int]
_TOKEN_RE = re.compile(r"\w+|[^\w\s]")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


def approx_tokens(text: str) -> int:
    """Deliberately generous stand-in for a WordPiece tokenizer: 1.3 x (words + punctuation).

    Overcounting keeps chunks below the embedding model's input limit. Phase 9 replaces it
    with the chosen embedding model's own tokenizer when that model is available."""
    return math.ceil(1.3 * len(_TOKEN_RE.findall(text)))


@dataclass(frozen=True)
class ChunkDraft:
    text: str
    page: int | None
    section: str | None
    n_tokens: int


@dataclass(frozen=True)
class _Unit:
    text: str
    page: int | None
    section: str | None


def _is_table(text: str) -> bool:
    lines = text.splitlines()
    return len(lines) > 2 and all(ln.lstrip().startswith("|") for ln in lines)


def _split_table(text: str, max_tokens: int, count: TokenCounter) -> list[str]:
    """Split a Markdown table between rows and repeat the header row in every piece."""
    lines = text.splitlines()
    header, rows = lines[:2], lines[2:]
    pieces: list[str] = []
    cur: list[str] = []
    for row in rows:
        if cur and count("\n".join(header + cur + [row])) > max_tokens:
            pieces.append("\n".join(header + cur))
            cur = []
        cur.append(row)
    if cur:
        pieces.append("\n".join(header + cur))
    return pieces


def _split_long(text: str, max_tokens: int, count: TokenCounter) -> list[str]:
    if count(text) <= max_tokens:
        return [text]
    if _is_table(text):
        return _split_table(text, max_tokens, count)
    pieces: list[str] = []
    for sentence in _SENTENCE_RE.split(text):
        if count(sentence) <= max_tokens:
            pieces.append(sentence)
            continue
        words, cur = sentence.split(), list[str]()
        for w in words:  # a single sentence longer than a chunk: cut it by words
            if cur and count(" ".join(cur + [w])) > max_tokens:
                pieces.append(" ".join(cur))
                cur = []
            cur.append(w)
        if cur:
            pieces.append(" ".join(cur))
    return pieces


def _tail(text: str, overlap: int, count: TokenCounter) -> str:
    """The shortest run of final words that holds at least `overlap` tokens."""
    words = text.split()
    for k in range(1, len(words) + 1):
        tail = " ".join(words[-k:])
        if count(tail) >= overlap:
            return tail
    return text


def chunk_blocks(
    blocks: list[Block],
    min_tokens: int = 300,
    max_tokens: int = 450,
    overlap: int = 50,
    count: TokenCounter = approx_tokens,
) -> list[ChunkDraft]:
    if not 0 <= overlap < min_tokens <= max_tokens:
        raise ValueError("need 0 <= overlap < min_tokens <= max_tokens")
    units = [_Unit(p, b.page, b.section) for b in blocks for p in _split_long(b.text, max_tokens, count)]
    drafts: list[ChunkDraft] = []
    cur: list[_Unit] = []

    def text_of(us: list[_Unit]) -> str:
        return "\n\n".join(u.text for u in us)

    def emit() -> None:
        if cur:
            t = text_of(cur)
            drafts.append(ChunkDraft(t, cur[0].page, cur[0].section, count(t)))

    for u in units:
        if not cur:
            cur = [u]
            continue
        new_section = u.section != cur[-1].section
        too_long = count(text_of(cur + [u])) > max_tokens
        if (new_section and count(text_of(cur)) >= min_tokens) or too_long:
            previous = text_of(cur)
            emit()
            cur = [u]
            ends_in_table_row = previous.splitlines()[-1].lstrip().startswith("|")
            if not new_section and overlap and not ends_in_table_row:
                tail = _Unit(_tail(previous, overlap, count), u.page, u.section)
                if count(text_of([tail, u])) <= max_tokens:
                    cur = [tail, u]
        else:
            cur.append(u)
    emit()
    return drafts
