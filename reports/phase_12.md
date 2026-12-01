# Phase 12 report: three-axis comparison

Date: 2026-11-10 (night). Status: **DONE, provisional on Axis 3** (human relevance labels pending).

- Script: `src/engineiq/evaluation/three_axis.py`; command `python -m engineiq.evaluation.three_axis`.
- Outputs: `results/phase12/three_axis.csv` (one row per dataset x model), `results/phase12/axis1_verdicts.csv`, and the generated `RESULTS.md` in the project root (no hand-typed numbers; rerun after any result changes, for example after the relevance labels are filled and `python -m engineiq.rag.eval_relevance` has run).
- Tests: `tests/unit/test_phase12.py` (2 tests on toy CSVs, including the case where accuracy differs).

Key findings (all from `RESULTS.md`):
- Accuracy: 0 of 24 test-set model pairs distinguishable (paired engine bootstrap); 3 of 12 validation pairs are.
- Uncertainty: after split-conformal widening, held-out validation coverage is within 0.018 of 0.90 for every model; capped-label test coverage is higher than raw-label coverage for every model (cap artifact). LightGBM has the narrowest intervals and the lowest raw-test coverage on both datasets.
- RAG compatibility (provisional): sensor_hit@5 0.94-0.97 for all models; LightGBM's evidence overlaps least with the neural models.
- Overall: no winner is named; the generated text checks the accuracy verdicts before it would ever name one.
- New observation: LightGBM's five seeds give identical results (seed standard deviation 0), so its training is deterministic; its "5-seed" numbers are effectively one run.

Controls (unchanged from Phases 5-6): same engine-level split, 30-cycle windows, RUL cap 125, seeds 42-46, official test engines; LightGBM uses engineered window features (documented in Phase 4).
