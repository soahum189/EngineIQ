# Phase 9 report: retrieval (BM25 + dense + RRF), query builder, gold set

Date: 2026-11-10 (built overnight by Claude while the user was away). Status: **code DONE and tested; dense results PENDING the Mac run** (the embedding model cannot be downloaded from Claude's Linux workspace, where Hugging Face is blocked).

## What was built

| File | What it does |
|---|---|
| `src/engineiq/rag/embed.py` | `SentenceTransformerEmbedder` (real model, lazy import, exact token counts) and `HashingEmbedder` (deterministic, no download; tests and smoke runs only, never reported) |
| `src/engineiq/rag/index.py` | Loads `chunks.jsonl` + `chunks_local.jsonl`; BM25 (`rank_bm25`) with a tokenizer that keeps Ps30, T24, s11, FD003 as single tokens; exact dense search (FAISS `IndexFlatIP`, numpy fallback with identical ranking); saves `index/embeddings.npy` + `meta.json` with the model name, chunk ids and a hash of the chunk files, so a stale index is refused. CLI `python -m engineiq.rag.index [--embedder model\|hashing]` |
| `src/engineiq/rag/retrieve.py` | `rrf_fuse` (k = 60, ranks from 1, deterministic tie-break) and `Retriever.retrieve(query or sub-queries, k, mode = rrf\|bm25\|dense)` returning chunk id, score, dense rank and BM25 rank |
| `src/engineiq/rag/query_builder.py` | Prediction (dataset, RUL, health state, top sensors) to one main query plus one sub-query per sensor. Sensor phrases parsed from `sensor_reference.md`; no component tags (limitation h); fault context is dataset-level only; operating settings skipped |
| `src/engineiq/rag/eval_retrieval.py` | Recall@1/3/5, MRR, nDCG@5 per mode, 95% bootstrap CIs over queries (2000 resamples, seed 42), paired RRF-minus-single differences, and a pooled review file |
| `src/engineiq/rag/example_retrievals.py` | Runs the whole chain on the 24 saved Phase 7 examples (4 models x 2 datasets x 3 examples, seed 42); this is Phase 10's input |
| `src/engineiq/rag/sensor_trends.py` | Measured sensor trends in the training data, used by the synthesized notes (Phase 8 support) |
| `data/knowledge_base/gold_retrieval.jsonl` | 20 draft queries (RAG-lite size), engineer-style wording; relevance stored as (doc_id, anchor phrase) so it survives re-chunking. `verified_by_human: false` for all |
| `tests/unit/test_rag_phase9.py` | 14 tests: RRF on toy rankings, k, tokenizer, BM25, embedder determinism, numpy vs FAISS agreement, index round trip and stale detection, retriever modes and sub-queries, query builder, metrics, anchor resolution, gold file, Phase 7 example contexts. No network |

Config added to `configs/base.yaml` under `rag:`: `embedding_model: BAAI/bge-small-en-v1.5`, `query_prefix` (the model card's retrieval instruction), `embed_batch_size`, `retrieval {top_k 5, rrf_k 60, dense_candidates 20, bm25_candidates 20}`, `gold_file`.

**Embedding model (open decision 4, now proposed and checked):** BAAI/bge-small-en-v1.5. Model card read on 2026-11-10: MIT license, 512-token maximum input, 384 dimensions, 33.4M parameters; the query instruction is optional for v1.5 and recommended for short queries against longer passages, so it is used for queries only. Chunks are at most 450 approximate tokens; the index build reports exact model token counts and the number of truncated chunks (`meta.json` -> `model_tokens`), so truncation will be visible, not silent.

## Commands (exact)

Linux workspace (what was run tonight):
```
PYTHONPATH=src python -m engineiq.rag.build_kb
PYTHONPATH=src python -m engineiq.rag.eval_retrieval --embedder none      # BM25 only
PYTHONPATH=src python -m engineiq.rag.index --embedder hashing            # smoke only
PYTHONPATH=src python -m engineiq.rag.eval_retrieval --embedder hashing   # smoke only -> results/phase9/smoke_hashing/
PYTHONPATH=src python -m engineiq.rag.example_retrievals --embedder none
PYTHONPATH=src python -m pytest -q tests/unit --ignore=tests/unit/test_service.py --ignore=tests/unit/test_uncertainty.py
ruff check src/engineiq/rag tests/unit/test_rag_phase8.py tests/unit/test_rag_phase9.py
```

Mac (to finish Phase 9; downloads the model once, about 130 MB):
```
cd ~/Desktop/engineiq && source .venv/bin/activate && pip install -e ".[dev]" && python -m engineiq.rag.index && python -m engineiq.rag.eval_retrieval && python -m engineiq.rag.example_retrievals && python -m pytest -q
```

## Results

| Check | Result |
|---|---|
| Phase 8 + 9 unit tests (Linux, no torch) | PASS: 50 tests (the torch-dependent `test_service.py` and `test_uncertainty.py` run on the Mac only) |
| ruff on the RAG package and tests | PASS |
| Knowledge base after tonight's additions | 13 documents, 162 chunks (135 shared, 27 local-only); `results/phase8/kb_stats.json` |
| BM25 on the 20 draft queries | `results/phase9/retrieval_metrics.csv` (table below) |
| Dense and RRF | PENDING (Mac run). The hashing smoke run in `results/phase9/smoke_hashing/` only proves the pipeline runs; its numbers mean nothing |
| Example retrievals (24 examples, BM25) | `results/phase9/example_retrievals.jsonl` |

BM25, 20 draft (unverified) queries, mean and 95% bootstrap CI over queries:

| Metric | Mean | 95% CI |
|---|---|---|
| Recall@1 | 0.338 | 0.183 - 0.504 |
| Recall@3 | 0.562 | 0.388 - 0.738 |
| Recall@5 | 0.671 | 0.512 - 0.825 |
| MRR | 0.696 | 0.548 - 0.840 |
| nDCG@5 | 0.598 | 0.457 - 0.738 |

How to read this: with 20 queries the CIs are wide (about +-0.15). The gold labels are a first draft by Claude and are incomplete (some retrieved chunks that are plausibly relevant are not labelled), so these numbers are lower bounds for BM25 and must not be quoted until the user has reviewed the gold set. Clear BM25 misses: q18 (constant sensors: the sensor-reference table chunks are not found) and q19 (N-CMAPSS additions: the relevant abstract ranks 11th).

## Deviations and decisions taken alone (user away; all reversible)

1. **C-MAPSS readme.txt included, local use only** (same terms as the PHM08 paper, option B). Earlier tonight Claude said it would add little; on checking, it is the only source in the corpus that names the two FD003 fault modes (HPC and fan degradation), which the notes and the query builder's fault context rely on. It stays out of every shared file. To undo: set `included?` to no in `SOURCES.md` and rebuild.
2. **Six synthesized notes written** (RAG-lite count). Two of them quote numbers measured by EngineIQ (`results/phase8/sensor_trends.csv`, `sensor_change_by_engine.csv`). New finding used in the fan note: the 100 FD003 training engines split exactly into 56 engines that follow the FD001 direction pattern (P30, phi, W31, W32 falling; BPR rising) and 44 engines with the opposite direction on all six of P30, phi, W31, W32, epr and BPR. The note calls the fan-mode reading of this split an inference, not ground truth.
3. **End matter removed from PDFs** (references, acknowledgements, author contributions in the last 40% of a document): this removed 26 chunks, mostly reference lists, which were pure noise for retrieval. New test added.
4. **FD004 engine counts:** the readme gives 248 train / 249 test; the data files and the review paper have 249 / 248. The note uses the data files and says so.
5. **faiss-cpu and sentence-transformers** added to `pyproject.toml` (listed in `INSTALL_LOG.md` with the uninstall command).

## Open issues

- **Gold set:** 20 draft queries need the user's review (BLOCKED_ON_HUMAN). `results/phase9/gold_review_pool.csv` lists every top-5 chunk that is not yet labelled (77 rows from BM25; it will grow after the dense run), with a `relevant_yes_no` column to fill in. Labelling the pool for all modes keeps the comparison fair.
- **FD003 example retrievals rarely reach the fan note** (1 of 60 FD003 hits under BM25). Check again after the dense run; if it stays low, consider adding the dataset's fault context as its own sub-query (Phase 10 decision).
- **A nomenclature chunk** (`ramasso_saxena_cmapss_review_2014-0027`, abbreviations list) shows up for unrelated queries; consider dropping abbreviation tables in ingest.
- **Synthesized notes and authored docs:** checked by Claude against their sources; human review still pending (the user declined for now on 2026-11-10).
- **Possible macOS issue on the Mac run:** FAISS and PyTorch can each load their own OpenMP library; if the run stops with "OMP: Error #15 ... libomp.dylib already initialized", paste the message. The fix is to make the dense index use the numpy backend on the Mac (same ranking), not to silence the check.

## Update 2026-11-10 02:15: the Mac run

- `python -m engineiq.rag.index` on the Mac: **BAAI/bge-small-en-v1.5, 162 chunks, 384 dims, exact model tokens max 494 / median 365 / limit 512, 0 truncated.**
- `python -m engineiq.rag.eval_retrieval` then crashed with `zsh: segmentation fault` (the FAISS + PyTorch OpenMP clash predicted above). Fix: `rag.retrieval.dense_backend: auto` = exact numpy search on macOS, FAISS elsewhere (`index.resolve_backend`); same ranking. The FAISS-versus-numpy test now runs in its own process. Deviation from the locked FAISS decision on macOS only, as allowed by the fallback rule.
- The evaluation was queued for the Mac (`jobs/queue/001_...`); results go into the table above when it has run.

## Mac results (runner job 001, 2026-11-10 02:27; embedder BAAI/bge-small-en-v1.5, numpy dense backend)

| Metric | BM25 | Dense | RRF |
|---|---|---|---|
| Recall@1 | 0.337 | 0.325 | 0.375 |
| Recall@3 | 0.562 | 0.525 | 0.579 |
| Recall@5 | 0.671 | 0.592 | 0.671 |
| MRR | 0.696 | 0.626 | 0.698 |
| nDCG@5 | 0.598 | 0.532 | 0.608 |

Paired differences (RRF minus BM25, RRF minus dense): no 95% CI excludes zero (RRF minus dense Recall@5: +0.079, CI 0.000 to 0.196, touching zero). Reading: on 20 draft queries the three retrievers are statistically indistinguishable; RRF is never worse than the better single retriever. Do not claim RRF "wins". Full test suite on the Mac: all passed (exit 0). Example retrievals rewritten in RRF mode.
