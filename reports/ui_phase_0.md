# Phase F0 Report: Reconnaissance & Data Contract (`reports/ui_phase_0.md`)

## 1. What Was Built / Inspected
- Saved the UI build prompt verbatim to `UI_AGENT_BRIEF.md`.
- Created safepoints before touching any UI code:
  - Git branch `safepoint-streamlit-v1` and tag `v1-streamlit-safepoint`.
  - Full working copy backup at `C:\Users\SOAHUM\OneDrive\Desktop\engineiq_safepoint_v1` (excluding `.venv`, `.git`, caches).
- Verified host toolchain (`node v24.18.0`, `npm 11.16.0`, `npx 11.16.0`).
- Audited every file under `results/`, `data/knowledge_base/`, `configs/`, `docs/`, `models_store/`, root Markdown reports (`RESULTS.md`, `LIMITATIONS.md`), `src/engineiq/service/app.py`, and all 11 route modules + helpers in `src/engineiq/dashboard/`.
- Authored `docs/UI_DATA_CONTRACT.md` containing one schema table per data file/template and the 11-route Streamlit-to-SPA parity matrix (plus `/present`).

## 2. Exact Commands Run
- `$env:PYTHONUTF8="1"; .venv\Scripts\python.exe tasks.py ui-check` -> exited 0 (`44` required UI files OK, `162` KB chunks, `17` saved explanations, `30` training logs).
- Python schema scan across `results/`, `data/knowledge_base/`, `configs/`, `docs/`, `models_store/`, and `src/engineiq/dashboard/`.

## 3. Acceptance Criteria (Gate F0)
| Criterion | Result | Evidence |
| --- | --- | --- |
| `UI_DATA_CONTRACT.md` covers every file the Streamlit UI reads (all 44 `ui-check` items + KB chunks + explanations + training logs + npz/paper files) | **PASS** | `docs/UI_DATA_CONTRACT.md` Sections 2–8 |
| Parity matrix maps each of the 11 Streamlit routes to a planned page | **PASS** | `docs/UI_DATA_CONTRACT.md` Section 1 |
| Repo-vs-prompt discrepancies recorded | **PASS** | Section 4 below |
| No frozen files altered | **PASS** | Only created `UI_AGENT_BRIEF.md`, `docs/UI_DATA_CONTRACT.md`, `reports/ui_phase_0.md` |

## 4. Repo-vs-Prompt Discrepancies Found ("Repo Wins")
1. **`docs/openapi_v0.3.0.json` vs `src/engineiq/service/app.py`:** `openapi_v0.3.0.json` lists 4 endpoints (`/v1/health`, `/v1/engines`, `/v1/predict`, `/v1/explain`), whereas `app.py` already includes 4 additional additive routes (`GET /v1/explanations`, `GET /v1/explanations/{dataset}/{model}/{seed}/{unit_id}`, `GET /v1/chunks`, `GET /v1/chunks/{chunk_id}`). Note: `/v1/chunks` already returns `local_only` via `Chunk.model_dump()`.
2. **Figures paths (`GET /v1/figures`):** Section 5.2 says `phase5 plots, results/paper figures`. In the repo, the 8 phase5 PNGs live in `results/phase5/figures/*.png`, the 2 calibration PNGs (`calibration_FD001.png`, `calibration_FD003.png`) live in `results/phase6/`, and `results/paper/` contains CSVs only (no PNGs).
3. **`results/phase6/predictions/*.npz` vs truth indices:** Phase 6 prediction `.npz` files store `center_{val,test}`, `std_{val,test}`, and `lo/hi_{val,test}_{80,90,95}`, without unit IDs or cycle numbers. Unit IDs, end cycles, and true RUL live in `results/phase5/predictions/truth_{FD001|FD003}.npz` (`units_val`, `end_val`, `y_val`, `test_units`, `y_test_raw`, `y_test_capped`). `/v1/results/intervals/{dataset}/{model}/{seed}/{unit}` must join these arrays cleanly (note: validation units have multi-cycle trajectories across `end_val`; official test units have 1 final window per unit).
4. **Sensor reference metadata (`GET /v1/sensors`):** No CSV exists for static sensor metadata; symbol/description/unit come from `data/knowledge_base/authored/sensor_reference.md`, component mapping + confidence from `configs/sensor_to_component.yaml` (`op1`–`op3` + 16 active sensors), and trends toward failure from `results/phase8/sensor_trends.csv` (`31` rows: 15 FD001 + 16 FD003 sensors).
5. **`relevance_labels.csv` (`notes` column & backup):** `relevance_labels_before_edit.csv` does not yet exist (will be created on first `PUT /v1/relevance-labels` write, never during tests). Changing a row via `PUT` will set `notes` to `"human_reviewed"` when empty or modified by human, preserving custom note text alongside `"human_reviewed"` if supplied.
6. **`results/phase10/failures.jsonl`:** Contains `11` rows (historical + current failures across prompts), matching `failures.jsonl` directly rather than `summary.json` `logged_failures_not_saved`.
7. **`results/phase4/training_logs/`:** Contains `30` full training CSVs plus `1` smoke CSV (`smoke_FD001_lstm_42.csv`); LightGBM has no epoch training curve CSV (deterministic tree model), so `models_store/**/metadata.json` (`40` real + `1` smoke) covers all 40 runs cleanly while `training-curves` serves the 30 neural runs (and returns empty/404 with clear detail for `lightgbm`).

## 5. Open Issues / Next Step
- Proceed to **Phase F1**: Implement `src/engineiq/service/results_store.py`, `src/engineiq/service/routes_results.py`, update `src/engineiq/service/app.py` to v0.4.0, export `docs/openapi_v0.4.0.json`, add comprehensive unit/snapshot/security tests in `tests/unit/test_results_api.py`, and verify with `pytest` and `mypy`.
