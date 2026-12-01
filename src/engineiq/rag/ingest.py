"""Phase 8: turn source files into clean text blocks (page and section kept per block)."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


@dataclass(frozen=True)
class Block:
    text: str
    page: int | None
    section: str | None


def clean_text(text: str) -> str:
    """Fix ligatures and end-of-line hyphenation, and join wrapped lines into one paragraph."""
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    text = text.replace("­", "")                       # soft hyphen
    text = re.sub(r"(\w)-\n\s*([a-z])", r"\1\2", text)      # hyphen-\nword -> hyphenword
    text = re.sub(r"\s*\n\s*", " ", text)                   # wrapped lines -> spaces
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def _mostly_words(text: str) -> bool:
    """Drop figure ticks, page numbers and other fragments with fewer than three words."""
    return len(re.findall(r"[A-Za-z]{2,}", text)) >= 3


def _is_contents_line(text: str) -> bool:
    """Table-of-contents entries end in dot leaders (e.g. 'Introduction........ 1')."""
    return bool(re.search(r"(\.{4,}|\u2026{2,})", text))


_BACK_MATTER = re.compile(r"(references?|bibliography|acknowledge?ments?|authorcontributions:.*)", re.DOTALL)


def is_back_matter_start(text: str, page_no: int, n_pages: int) -> bool:
    """True for the heading that starts the end matter (acknowledgements, author
    contributions, references) in the last 40% of a document. Spaces are removed
    first so that small-caps headings such as "R EFERENCES" match; the page limit
    keeps front-matter headings (a report's early Acknowledgments) from matching."""
    key = re.sub(r"\s+", "", text).lower()
    return page_no > 0.6 * n_pages and bool(_BACK_MATTER.fullmatch(key))


def load_pdf(path: str | Path) -> list[Block]:
    import pymupdf  # imported here so the rest of the package works without it

    doc = pymupdf.open(str(path))
    pages = [[b[4] for b in doc[i].get_text("blocks") if b[6] == 0] for i in range(doc.page_count)]
    # lines repeated on at least half of the pages are running headers or footers
    line_counts = Counter(
        ln.strip() for blocks in pages for ln in {x.strip() for b in blocks for x in b.splitlines()}
        if ln.strip()
    )
    repeated = {ln for ln, n in line_counts.items() if len(pages) > 2 and n >= len(pages) / 2}
    out: list[Block] = []
    for page_no, blocks in enumerate(pages, start=1):
        drop_cap = ""
        for raw in blocks:
            kept = "\n".join(x for x in raw.splitlines() if x.strip() not in repeated)
            text = clean_text(kept)
            if is_back_matter_start(text, page_no, len(pages)):
                return out  # everything after this heading is end matter
            if re.fullmatch(r"[A-Z]", text):        # a large initial letter set as its own block
                drop_cap = text
                continue
            if drop_cap and text[:1].islower():  # first lowercase-initial block on the page
                text, drop_cap = drop_cap + text, ""
            if text and _mostly_words(text) and not _is_contents_line(text):
                out.append(Block(text=text, page=page_no, section=None))
    return out


def split_front_matter(text: str) -> tuple[dict[str, Any], str]:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            meta = yaml.safe_load(text[4:end]) or {}
            return meta, text[end + 4:].lstrip("\n")
    return {}, text


def load_markdown(path: str | Path) -> list[Block]:
    """One block per paragraph (or table); each block carries the heading it sits under."""
    _, body = split_front_matter(Path(path).read_text(encoding="utf-8"))
    out: list[Block] = []
    section: str | None = None
    para: list[str] = []

    def flush() -> None:
        if para:
            is_table = all(x.lstrip().startswith("|") for x in para)
            text = "\n".join(para) if is_table else clean_text("\n".join(para))
            if text:
                out.append(Block(text=text, page=None, section=section))
            para.clear()

    for line in body.splitlines():
        m = HEADING_RE.match(line)
        if m:
            flush()
            section = m.group(2)
        elif not line.strip():
            flush()
        else:
            para.append(line)
    flush()
    return out


def load_document(path: str | Path) -> list[Block]:
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix in {".md", ".txt"}:
        return load_markdown(path)
    raise ValueError(f"unsupported file type: {path}")
