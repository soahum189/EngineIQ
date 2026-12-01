# EngineIQ model card

## Intended use
Research and teaching: remaining-useful-life (RUL) prediction with uncertainty, sensor attribution and evidence-grounded explanations on the simulated NASA C-MAPSS turbofan data (FD001, FD003). **Not for real maintenance decisions.** See `LIMITATIONS.md`.

## Models (all trained under identical conditions)
| Model | Type | Inputs | Uncertainty |
|---|---|---|---|
| LSTM | PyTorch, 2 layers, hidden 64, dropout 0.2 | 30-cycle window of 3 operating settings + non-constant sensors (min-max scaled on training engines) | MC Dropout, 50 passes |
| GRU | PyTorch, 2 layers, hidden 64, dropout 0.2 | same | MC Dropout |
| CNN-LSTM | PyTorch, 32 channels, kernel 3, LSTM hidden 64 | same | MC Dropout |
| LightGBM | 500 trees max, lr 0.05, depth 6, early stopping 30 | engineered features of the same window (documented deviation) | quantile heads 0.05 / 0.95 (`boost_from_average=False`) |

All: RUL label = cycles to failure capped at 125; 80/20 split by engine (seed 42); training seeds 42-46; 90% intervals widened by split-conformal calibration on validation engines (before and after both reported). Configuration: `configs/base.yaml`.

## Evaluation
Generated in `RESULTS.md` (`python tasks.py results`). Test RMSE about 14-15 cycles on raw labels for all models; no pair of models distinguishable on the test sets.

## Retrieval and explanation layer
- Embedding model: BAAI/bge-small-en-v1.5 (MIT license, 512-token input, 384 dimensions); BM25 + dense retrieval fused with RRF (k = 60), top 5.
- Explanation LLM: not chosen yet (Phase 10 runs on the Windows GPU laptop; `rag.llm` in the config). Prompt `prompts/explain_v1.txt`, temperature 0, JSON output, validator rules R1-R7.

## Deviations from the original brief
- Python 3.13 instead of 3.11.
- Phase 2 (EDA) skipped.
- Split counts differ from the brief's example numbers (different shuffle; totals match).
- LightGBM trained by `run_gbm.py`, on engineered window features, with quantile fix A chosen on validation pinball loss only.
- Conformal calibration applied to all models identically.
- RAG-lite scale: 13 documents / 162 chunks instead of 20-40 documents; 20 gold queries; 40 relevance pairs.
- Two knowledge-base sources are local-use only (unverified redistribution terms).
- Exact numpy dense search on macOS instead of FAISS.
- Older run metadata records `git_sha = "unavailable"` (no git at the time).
