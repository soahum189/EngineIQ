# Phase 8 report: RAG knowledge base

> **Current state (read first):** the numbers just below are from the first build (3 documents, 35 chunks). The knowledge base now has **13 documents, 162 chunks (135 shareable, 27 local-only)**; see the update sections at the end of this report and CONTEXT.md section 7B.1.

Date: 2026-11-10. Machine: the project folder on the MacBook Air; code was run and tested by Claude in a Linux shell on that Mac (Python 3.13.18), not yet in a Python environment of the user's own.

**Status: code DONE; corpus BLOCKED_ON_HUMAN.** The build pipeline, schema, tagging and tests work and pass. The corpus has 3 documents against the brief's 20-40, because source documents must be downloaded by a person (see Open issues).

## Built

- `src/engineiq/rag/schema.py`: pydantic models `Source` (one SOURCES.md row) and `Chunk` (brief fields + text, n_tokens, text_sha256, tag_review_status + local_only). Rejects unknown fields, bad ids, unknown tags, and text that does not match its hash.
- `src/engineiq/rag/sources.py`: reads the source register `data/knowledge_base/SOURCES.md`.
- `src/engineiq/rag/ingest.py`: PDF loading with pymupdf (ligatures, hyphenation, running headers/footers, page numbers, table-of-contents lines), Markdown loading (front matter, sections, tables).
- `src/engineiq/rag/chunking.py`: 300-450 tokens, 50 overlap; splits on headings, then paragraphs, then sentences, then words; tables split between rows with the header repeated; no overlap across headings or after table rows; never crosses a document.
- `src/engineiq/rag/tagging.py` and `docs/KB_TAGGING_RULES.md`: rule-based sensor, component and fault-mode tags.
- `src/engineiq/rag/build_kb.py`: deterministic build; writes `processed/chunks.jsonl` (shareable) and `processed/chunks_local.jsonl` (local-only, git-ignored) and `results/phase8/kb_stats.json`.
- `configs/base.yaml`: new `rag:` section (kb_dir, chunk_tokens, token_counter); `src/engineiq/config.py`: optional `rag` field.
- Knowledge base: `data/knowledge_base/SOURCES.md`; `raw/phm08_damage_propagation.pdf` (local use only); `authored/sensor_reference.md`; `authored/engineiq_project_note.md`.
- `tests/unit/test_rag_phase8.py` (21 tests).
- `.gitignore`, `.env.example`, `CONTEXT.md` (S.3 steps 5, 6, 8; GitHub itself skipped by the user's choice).
- `pyproject.toml`: now also lists fastapi, uvicorn, httpx, streamlit, requests (service and dashboard, previously installed by hand) and pymupdf, rank_bm25 (Phase 8). Found on the first Mac install, where `tests/unit/test_service.py` could not import fastapi.

## Exact commands (macOS Terminal, project root, virtual environment active)

```bash
python -m engineiq.rag.build_kb            # full build
python -m engineiq.rag.build_kb --smoke    # one authored document only
python -m pytest tests/unit/test_rag_phase8.py
```

## Acceptance (reconstructed spec; the original was cut off)

| Check | Result |
|---|---|
| Every included document in SOURCES.md has title, URL, license, date | PASS (3 of 3) |
| chunks validate against the schema | PASS (35 of 35 re-validated from the files) |
| no chunk lacks doc_id | PASS (0) |
| counts printed (documents, chunks, token lengths, tag coverage) | PASS (`results/phase8/kb_stats.json`) |
| unit tests | PASS (21 passed; also test_health 4 and test_phase3 8 still pass with the config change) |
| full suite on the user's Mac (Python 3.13.18, .venv) | PASS: 42 passed, 1 warning (Starlette/httpx deprecation), 2026-11-10 |
| deterministic build (same inputs, identical files) | PASS (two builds, identical sha256 of both chunk files and the stats file) |
| corpus of 20-40 license-verified documents | NOT MET: 3 documents (BLOCKED_ON_HUMAN) |
| chunk tags reviewed | PENDING (BLOCKED_ON_HUMAN) |
| reports/BLOCKERS.md updated | PASS |

## Key numbers (`results/phase8/kb_stats.json`)

- 3 documents (1 local-only), 35 chunks: 6 shareable, 29 local-only (PHM08 paper).
- Chunk length (approximate tokens): min 129, median 392, max 446; 0 above 450; 7 below 300 (ends of documents and sections).
- Tag coverage: component 14, sensor 6, fault mode 2 chunks.

## RAG dependency check (S.3 step 11)

`pymupdf`, `rank_bm25`, `faiss-cpu` and `sentence-transformers` all resolve to binary wheels for Python 3.13 on both macOS arm64 and Windows x64 (uv resolver, wheels only, 2026-11-10). Open decision 10 is resolved: the exact-numpy fallback for FAISS is not needed. pymupdf and rank_bm25 were installed and used in Claude's shell; faiss-cpu and sentence-transformers will be installed in Phase 9.

## Deviations

1. Token counts use an approximation, 1.3 x (words + punctuation), instead of the embedding model's own tokenizer: the embedding model is still OPEN and Claude's shell cannot reach Hugging Face. The approximation overcounts on purpose so chunks stay under a 512-token input limit; Phase 9 checks the real counts.
2. Project-authored documents live in `data/knowledge_base/authored/` (committable), separate from `raw/` (third-party, git-ignored).
3. Option B for the PHM08 paper is implemented with a `local_only` chunk field and a separate, git-ignored `chunks_local.jsonl`.
4. The tag vocabulary has no high-pressure turbine (HPT) tag, so HPT text gets no component tag (documented in `docs/KB_TAGGING_RULES.md`).

## Open issues

- Corpus: download the three license-checked candidates listed in SOURCES.md (C-MAPSS user's guide; Ramasso and Saxena 2014; Arias Chao et al. 2021), then keep sourcing toward 20-40 documents, or decide to accept the smaller RAG-lite scale.
- Synthesized notes (4-6 for RAG-lite, about 10 for the full corpus) are not written yet; they should be derived from the downloaded sources.
- Review `authored/sensor_reference.md`, `authored/engineiq_project_note.md` and the chunk tags.
- Decide whether the C-MAPSS `readme.txt` may be used locally (currently excluded).
- The column-to-symbol mapping (column sN = N-th row of Table 2) is a community convention, not stated by the dataset; it is flagged in the sensor reference.
- Cosmetic: one drop-cap letter on page 1 of the PHM08 PDF is not extracted ("ata-driven").
- Service notes in `service/app.py` say test coverage was "about 77-89%" and that predictions are "capped at 125"; the files show 0.765-0.863 (raw labels) and 0.878-0.896 (capped), and the per-seed maximum test prediction averages 128.4 cycles (FD001 CNN-LSTM). Fix the wording in Phase 14.
- The phase reports `phase_0.md` to `phase_7b` are not in this copy of the project.

## Update 2026-11-10: N-CMAPSS paper added

- arias_chao_ncmapss_2021 (CC BY 4.0, 14 pages) registered in SOURCES.md and moved out of Candidates.
- KB now: 6 documents, 170 chunks (141 shared, 29 local-only), tokens min 91 / median 402.5 / max 450, 0 chunks above max.
- Phase 8 unit tests: 21 passed (VM).
- Known nit: the page-1 journal URL (mdpi.com/journal/data) survives cleaning in chunk arias_chao_ncmapss_2021-0003. Harmless for retrieval; fix later if it shows up in answers.

## Update 2026-11-10 (night): notes, readme, end matter

- Added `cmapss_readme` (local use only, option B; the only source naming the FD003 fault modes) and six synthesized notes (`authored/note_*.md`), all registered in `SOURCES.md`.
- New `python -m engineiq.rag.sensor_trends` -> `results/phase8/sensor_trends.csv` and `sensor_change_by_engine.csv` (numbers quoted in the HPC and fan notes).
- PDFs: references, acknowledgements and author contributions in the last 40% of a document are dropped (`ingest.is_back_matter_start`).
- Both authored docs re-checked against PHM08 Table 2, `configs/base.yaml`, the code and `results/phase6/uncertainty_table.csv`: all numbers match (coverage 0.765-0.863 raw / 0.878-0.896 capped, true test RUL max 145, constant sensors s1, s5, s10 (FD001 only), s16, s18, s19).
- KB now: **13 documents, 162 chunks (135 shared, 27 local-only)**; tokens min 43 / median 392 / max 450 (`results/phase8/kb_stats.json`).
- Phase 8 tests: 23 passed (2 new: end-matter detection, sensor trends on toy data).
- Human review of all authored documents and notes: still PENDING.
