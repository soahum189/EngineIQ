# Phase 11 report: RAG evaluation and Axis 3 (prep)

Date: 2026-11-10 (night). Status: **script DONE and tested; full run queued on the Mac** (`jobs/queue/002_axis3_occlusion_and_retrieval.sh`; neural-model occlusion needs PyTorch).

## Design (`src/engineiq/rag/axis3.py`)

1. `python -m engineiq.rag.axis3 occlusion`: occlusion top-3 for every official test engine (100 per dataset), 4 models, seed 42 -> `results/phase11/occlusion_all.csv` (2,400 rows expected).
2. `python -m engineiq.rag.axis3 retrieve`: queries from each model's own top sensors, top-5 retrieval (RRF), and per engine: `tag_precision` (secondary, circular, limitation h), `sensor_hit`, `share_authored`; per-model means with 95% bootstrap CIs over engines, paired model differences, evidence overlap (Jaccard) between models on the same engine; writes `data/knowledge_base/relevance_labels.csv` (40 stratified pairs, rubric 0/1/2) for the user. Human labels are the PRIMARY evidence.

## Checks run tonight (Linux workspace, LightGBM only, BM25)

- LightGBM occlusion reproduces the Phase 7 FD001 examples exactly (same top-3 sensors, deltas and predictions). On FD003, the Linux base prediction differs from the Windows Phase 7 value by about 0.2-1.4 cycles on the three example engines (occluded predictions are the same), so the top-3 deltas shift by that amount and one pair of near-tied sensors swaps order. Likely floating-point differences in the engineered features near a tree split; the Mac run is the reference.
- BM25 smoke result: `tag_precision` is 1.00 (FD001) and 1.00 (FD003): the proxy saturates on this small, sensor-heavy corpus, so it cannot separate models. `sensor_hit` 0.98. The evidence-overlap metric and the human labels will carry Axis 3.
- 4 unit tests (`tests/unit/test_rag_phase11.py`).

## Left

- The Mac run (queued), then the summary into this report.
- The user labels `relevance_labels.csv` (BLOCKED_ON_HUMAN).

## Mac results (runner job 003, 2026-11-10 02:29; seed 42; 4 models x 200 official test engines; RRF top-5)

Each model ran in its own process (job 002 had crashed with a segmentation fault when LightGBM followed the PyTorch models in one process).

Mean over 100 engines per dataset (95% bootstrap CIs in `results/phase11/axis3_summary.csv`):

| Dataset | Model | sensor_hit | tag_precision (circular) | share of authored evidence |
|---|---|---|---|---|
| FD001 | LSTM | 0.960 | 0.982 | 0.674 |
| FD001 | GRU | 0.956 | 0.994 | 0.702 |
| FD001 | CNN-LSTM | 0.962 | 0.986 | 0.690 |
| FD001 | LightGBM | 0.964 | 0.978 | 0.672 |
| FD003 | LSTM | 0.950 | 0.968 | 0.720 |
| FD003 | GRU | 0.944 | 0.988 | 0.688 |
| FD003 | CNN-LSTM | 0.968 | 0.998 | 0.704 |
| FD003 | LightGBM | 0.938 | 0.994 | 0.702 |

Evidence overlap between models on the same engine (mean Jaccard of the top-5 sets): neural pairs 0.68-0.80 (GRU-LSTM highest, 0.79-0.80); LightGBM vs any neural model 0.63-0.66. So the model choice changes about a third of the retrieved evidence, and LightGBM differs most, consistent with its different top sensors (FD001: T50 s4 most often; FD003: T30 s3; the neural models lead with Ps30 s11, or P30 s7 / phi s12 / Nc s9 in FD003).

Paired differences: 8 of 36 CIs exclude zero, all small (at most 0.03) and mostly on the circular tag proxy. **Reading: the automatic metrics are near their ceiling and cannot separate the models in a meaningful way; Axis 3 must rest on the human relevance labels** (`data/knowledge_base/relevance_labels.csv`, 40 pairs, 5 per dataset-model, BLOCKED_ON_HUMAN). Multiple comparisons were not corrected; with 36 tests, a few CIs excluding zero are expected by chance.

Cosmetic fix after this run: sensor phrases lowercased the first letter of "LPT coolant bleed" ("lPT"). Fixed in `query_builder.py` (test added) and in the saved text; retrieval was queued to rerun (job 006) to confirm the numbers.

## Cross-machine check (added 2026-11-10 afternoon)

Against the Windows Phase 7 examples (24 engine-model pairs), the Mac run (job 003) reproduces the predictions and top-3 sensors exactly for LSTM, GRU and CNN-LSTM on both datasets and for LightGBM on FD001. LightGBM FD003 differs on all three example engines (59.32 -> 60.21, 118.54 -> 118.70, 6.71 -> 8.07 cycles); the Mac and Claude's Linux workspace agree with each other, so the difference is Windows versus macOS/Linux. For engine 37 two near-tied sensors swap order. Saved Phase 5-6 results are unaffected.
