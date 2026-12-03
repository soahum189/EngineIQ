# EngineIQ UI Data Contract (`docs/UI_DATA_CONTRACT.md`)

This document specifies every data source read by the EngineIQ Streamlit dashboard (`src/engineiq/dashboard/`) and the new React + TypeScript frontend (`frontend/`) via FastAPI v0.4.0 (`src/engineiq/service/`).

**Rules enforced by this contract:**
- The frontend **never** reads files directly from disk; all data comes from FastAPI endpoints.
- Every results endpoint returns `source_file` (relative repo path) and `generated_at` (ISO-8601 UTC mtime).
- Where `UI_AGENT_BRIEF.md` and the repository differ, **the repository wins** (see `reports/ui_phase_0.md`).

---

## 1. Streamlit-to-Frontend Feature Parity Matrix

| # | Streamlit Route (`src/engineiq/dashboard/app_pages/`) | Planned React Route | Primary Endpoints | Parity Notes |
| --- | --- | --- | --- | --- |
| 1 | `overview.py` (`Overview`) | `/` | `/v1/meta`, `/v1/results/overview`, `/v1/results/report` | Server-computed headline verdict, 3-axis table, KPI strip, clickable SVG pipeline, limitations + `RESULTS.md` collapsible |
| 2 | `accuracy.py` (`Accuracy (Axis 1)`) | `/accuracy` | `/v1/results/accuracy`, `/v1/results/accuracy/pairwise`, `/v1/results/predictions/{ds}/{model}/{seed}`, `/v1/results/worst-engines`, `/v1/results/overview`, `/v1/figures` | Replaces static Matplotlib PNGs with interactive ECharts (ForestPlot, Scatter, Error vs RUL, Residuals, Val Trajectory, Worst overlap) |
| 3 | `uncertainty.py` (`Uncertainty (Axis 2)`) | `/uncertainty` | `/v1/results/uncertainty`, `/v1/results/uncertainty/raw-by-bucket`, `/v1/results/intervals/{ds}/{model}/{seed}/{unit}`, `/v1/results/overview`, `/v1/figures` | Calibration curve (before/after), width & critical width bars, raw MC Dropout bucket heatmap/bars, interval fan chart, LightGBM quantile method note |
| 4 | `attribution.py` (`Attribution`) | `/attribution` | `/v1/results/attribution/global`, `/v1/results/attribution/stability`, `/v1/results/attribution/components`, `/v1/results/attribution/local`, `/v1/sensors` | Global permutation bars + sensor×model heatmap, stability Kendall tau & top-5 matrices, unreviewed component stacked bars, occlusion diverging bars, sensor table |
| 5 | `retrieval_kb.py` (`Retrieval & KB`) | `/retrieval` | `/v1/kb/stats`, `/v1/kb/documents`, `/v1/chunks`, `/v1/chunks/{chunk_id}`, `/v1/results/retrieval/metrics`, `/v1/results/retrieval/examples`, `/v1/results/retrieval/gold` | KB stats & licenses, virtualized filterable chunk browser + ChunkDrawer (`local_only` badge), BM25/Dense/RRF metrics & paired tests, 24 example retrievals, draft gold status |
| 6 | `explanations.py` (`Explanations`) | `/explanations` & `/explanations/spot-check` | `/v1/engines`, `/v1/predict`, `/v1/explain`, `/v1/explanations`, `/v1/explanations/{ds}/{model}/{seed}/{unit}`, `/v1/results/explanations/summary`, `/v1/spot-check` (GET/PUT) | Cache-first predict+explain, generating/cancel/300s/503/insufficient_evidence/unavailable states, R1–R7 checklist, saved gallery (never shows aggregate `pass_rate`), dedicated human spot-check route |
| 7 | `relevance.py` (`Relevance study (Axis 3)`) | `/relevance` | `/v1/results/relevance`, `/v1/results/axis3`, `/v1/relevance-labels` (GET/PUT), `/v1/relevance/rerun` (POST) | Pinned Notice B, human/LLM relevance summary (mean, >=1, =2 with CIs, `n`), secondary Axis 3 automatic metrics (`tag_precision` flagged circular/saturated), 40-pair editor with backup & `human_reviewed` note on edits |
| 8 | `training_repro.py` (`Training & reproducibility`) | `/training` | `/v1/results/runs`, `/v1/results/training-curves/{ds}/{model}/{seed}`, `/v1/config`, `/v1/results/overview`, `/v1/meta`, `/v1/verify` | 40-run table (no `train_seconds`), epoch train/val loss curves, collapse note (min pred std 38.0), read-only effective config, repro commands |
| 9 | `export_print.py` (`Export & print`) | `/export` | `/v1/verify`, table/chart data hooks | CSV & SVG/PNG export per table/chart, client-side ZIP results bundle strictly excluding `local_only` KB chunks (27/162) |
| 10 | `printable_summary.py` (`Printable summary`) | `/summary` | `/v1/meta`, `/v1/results/overview`, `/v1/results/accuracy`, `/v1/results/uncertainty`, `/v1/results/relevance` | One A4 `@media print` page: headline, 3-axis table, 4 key charts, 3 notices, limitations |
| 11 | `verification.py` (`Verification`) | `/verification` | `/v1/verify`, `/v1/health`, `/v1/meta` | All 44 required UI files, 162 KB chunks, 17 saved explanations, 30 training logs, API v0.4.0 & OpenAPI snapshot status, data fingerprint |
| 12 *(new)* | *(Presentation walkthrough)* | `/present` | Same cached read hooks as routes 1–8 | 10-slide keyboard-driven viva Presenter mode with live charts, timer, persistent notices |

---

## 2. Verification & Narrative Files (`ui-check` Baseline = 44 Files + Artifacts)

### `RESULTS.md`
- **Path:** `RESULTS.md` (cp1252 `±` character possible -> read UTF-8 with cp1252 fallback, serve UTF-8)
- **Format / Size:** Markdown (~4.8 KB)
- **Used by Page:** `/`, `/training`
- **Endpoint:** `GET /v1/results/report`

### `LIMITATIONS.md`
- **Path:** `LIMITATIONS.md`
- **Format / Size:** Markdown (~3.6 KB)
- **Used by Page:** `/`, `/summary`
- **Endpoint:** `GET /v1/meta` (included in limitations list)

### `configs/base.yaml`
- **Path:** `configs/base.yaml`
- **Keys:** `seed`, `training_seeds`, `paths`, `data`, `training`, `models`, `uncertainty`, `health`, `attribution`, `evaluation`, `rag`
- **Used by Page:** `/`, `/training`, `/verification`
- **Endpoint:** `GET /v1/meta`, `GET /v1/config`

### `configs/sensor_to_component.yaml`
- **Path:** `configs/sensor_to_component.yaml`
- **Keys:** `sensors` (16 sensor mappings with `component`, `confidence`), `operating_settings` (`op1`–`op3`)
- **Used by Page:** `/attribution`
- **Endpoint:** `GET /v1/results/attribution/components`, `GET /v1/sensors`

### `results/phase1/dataset_verification.json`
- **Path:** `results/phase1/dataset_verification.json`
- **Keys:** `FD001`, `FD003` (train/test file SHA256 hashes, engine/row counts)
- **Used by Page:** `/verification`, Footer
- **Endpoint:** `GET /v1/meta`, `GET /v1/verify`

### `results/phase3/split_manifest_FD001.json` & `results/phase3/split_manifest_FD003.json`
- **Path:** `results/phase3/split_manifest_{dataset}.json`
- **Keys:** `subset` (`str`), `seed` (`int`), `train_units` (`list[int]`, len=80), `val_units` (`list[int]`, len=20), `features` (`list[str]`, 18 for FD001, 19 for FD003)
- **Used by Page:** `/training`, `/accuracy` (engine selector for val trajectories)
- **Endpoint:** `GET /v1/meta`, `GET /v1/results/runs`

### `models_store/{run}/metadata.json` (41 files: 40 full runs + 1 smoke run)
- **Path:** `models_store/{FD001|FD003}_{lstm|gru|cnn_lstm|lightgbm}_{42..46}/metadata.json` (plus `smoke_FD001_lstm_42`)
- **Keys:** `dataset`, `model`, `seed`, `smoke`, `git_sha`, `config_hash`, `data_checksum`, `n_features`, `features`, `param_count`, `library_versions`, `best_epoch`, `epochs_run`, `best_val_rmse_cycles`, `val_pred_std_cycles`, `collapsed`, `train_seconds` *(stripped/flagged in API response per Hard Rule 5)*, `sanity_check_only`
- **Used by Page:** `/training`, `/verification`
- **Endpoint:** `GET /v1/results/runs`, `GET /v1/meta`

### `results/phase4/training_logs/{FD001|FD003}_{cnn_lstm|gru|lstm}_{42..46}.csv` (30 files + 1 smoke)
- **Rows:** 15–40 epochs per file (smoke has 3)
- **Columns:**
  | Column | Type |
  | --- | --- |
  | `epoch` | `int64` |
  | `train_loss` | `float64` |
  | `val_loss` | `float64` |
  | `val_rmse_cycles` | `float64` |
  | `val_pred_std_cycles` | `float64` |
  | `lr` | `float64` |
  | `seconds` | `float64` |
- **Used by Page:** `/training`
- **Endpoint:** `GET /v1/results/training-curves/{dataset}/{model}/{seed}`

---

## 3. Axis 1 — Accuracy & Prediction Files (`results/phase5/`)

### `results/phase5/accuracy_table.csv` (24 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `split` (`str`: `val`, `test_raw`, `test_capped`), `rmse_mean` (`float64`), `rmse_std` (`float64`), `mae_mean` (`float64`), `mae_std` (`float64`), `nasa_mean` (`float64`), `nasa_std` (`float64`), `rmse_0_30` (`float64`), `rmse_30_100` (`float64`), `rmse_100_125` (`float64`), `rmse_ci_lo` (`float64`), `rmse_ci_hi` (`float64`), `n_engines` (`int64`)
- **Used by Page:** `/accuracy`, `/summary`, `/verification`
- **Endpoint:** `GET /v1/results/accuracy`

### `results/phase5/pairwise_tests.csv` (36 rows)
- **Columns:** `dataset` (`str`), `split` (`str`: `val`, `test_raw`, `test_capped`), `model_a` (`str`), `model_b` (`str`), `mean_diff_a_minus_b` (`float64`), `ci_lo` (`float64`), `ci_hi` (`float64`), `verdict` (`str`)
- **Used by Page:** `/accuracy`, `/verification`
- **Endpoint:** `GET /v1/results/accuracy/pairwise`

### `results/phase5/per_run_metrics.csv` (120 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `seed` (`int64`), `split` (`str`), `rmse` (`float64`), `mae` (`float64`), `nasa` (`float64`), `rmse_0-30` (`float64`), `rmse_30-100` (`float64`), `rmse_100-125` (`float64`)
- **Used by Page:** `/`, `/accuracy`, `/training`
- **Endpoint:** `GET /v1/results/accuracy`, `GET /v1/results/runs`

### `results/phase5/predictions/{dataset}_{model}_{seed}.npz` (40 files) & `truth_{dataset}.npz` (2 files)
- **Prediction `.npz` arrays:** `val` (`float32[3490]` for FD001 / `float32[4128]` for FD003), `test` (`float32[100]`)
- **Truth `.npz` arrays:** `y_val` (`float32[N_val]`), `units_val` (`int64[N_val]`), `end_val` (`int64[N_val]`), `y_test_raw` (`float32[100]`), `y_test_capped` (`float32[100]`), `test_units` (`int64[100]`)
- **Used by Page:** `/accuracy`
- **Endpoint:** `GET /v1/results/predictions/{dataset}/{model}/{seed}` (server-downsampled, max 5,000 points)

### `results/phase5/figures/*.png` (8 files)
- **Files:** `FD001_error_vs_rul_test.png`, `FD001_residuals_val.png`, `FD001_scatter_test.png`, `FD001_trajectories_val.png`, `FD003_error_vs_rul_test.png`, `FD003_residuals_val.png`, `FD003_scatter_test.png`, `FD003_trajectories_val.png`
- **Used by Page:** `/accuracy`, `/export`
- **Endpoint:** `GET /v1/figures`, `GET /v1/figures/{id}`

---

## 4. Axis 2 — Uncertainty & Conformal Calibration Files (`results/phase6/`)

### `results/phase6/uncertainty_table.csv` (72 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `split` (`str`), `level` (`float64`), `q_cycles` (`float64`), `before_picp` (`float64`), `after_picp` (`float64`), `after_picp_std` (`float64`), `before_mpiw` (`float64`), `after_mpiw` (`float64`), `before_picp_crit` (`float64`), `after_picp_crit` (`float64`), `before_mpiw_crit` (`float64`), `after_mpiw_crit` (`float64`)
- **Used by Page:** `/uncertainty`, `/summary`, `/verification`
- **Endpoint:** `GET /v1/results/uncertainty`

### `results/phase6/uncertainty_table_raw.csv` (72 rows) & `per_run_uncertainty.csv` (360 rows) & `calibration_error_raw.csv` (24 rows)
- **Columns (`uncertainty_table_raw.csv`):** `dataset`, `model`, `split`, `level`, `picp_mean`, `picp_std`, `mpiw_mean`, `mpiw_std`, `picp_crit_mean`, `mpiw_crit_mean`, `coverage_minus_nominal`
- **Used by Page:** Reference / `/uncertainty`
- **Endpoint:** `GET /v1/results/uncertainty`

### `results/phase6/per_run_conformal.csv` (360 rows)
- **Columns:** `dataset`, `model`, `seed`, `split`, `level`, `q_cycles`, `before_picp`, `before_mpiw`, `before_picp_crit`, `before_mpiw_crit`, `after_picp`, `after_mpiw`, `after_picp_crit`, `after_mpiw_crit`
- **Used by Page:** `/uncertainty`
- **Endpoint:** `GET /v1/results/uncertainty`

### `results/phase6/calibration_curve.csv` (990 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `seed` (`int64`), `split` (`str`), `nominal` (`float64`), `empirical` (`float64`)
- **Used by Page:** `/uncertainty`, `/verification`
- **Endpoint:** `GET /v1/results/uncertainty`

### `results/phase6/calibration_FD001.png` & `results/phase6/calibration_FD003.png`
- **Used by Page:** `/uncertainty`, `/export`
- **Endpoint:** `GET /v1/figures`, `GET /v1/figures/{id}`

### `results/phase6/predictions/{dataset}_{model}_{seed}.npz` (40 files)
- **Arrays:** `center_val`, `std_val`, `lo_val_{80,90,95}`, `hi_val_{80,90,95}` (shape `[3490]` / `[4128]`), `center_test`, `std_test`, `lo_test_{80,90,95}`, `hi_test_{80,90,95}` (shape `[100]`). Joined with `truth_{dataset}.npz` for `units_val`, `end_val`, `y_val`, `test_units`, `y_test_raw`.
- **Used by Page:** `/uncertainty` (Interval fan chart)
- **Endpoint:** `GET /v1/results/intervals/{dataset}/{model}/{seed}/{unit}`

---

## 5. Supplemental Paper Analysis CSVs (`results/paper/`)

| File | Rows | Columns | Used by Page | Endpoint |
| --- | --- | --- | --- | --- |
| `results/paper/counts.csv` | 2 | `dataset, n_features, n_train_windows, frac_train_windows_at_cap, n_test_engines, n_test_above_cap, n_test_eol_lt30, max_test_rul, n_val_engines, n_val_windows, frac_val_windows_at_cap, binomial_se_coverage_p085` | `/uncertainty`, `/training`, `/accuracy` | `/v1/meta`, `/v1/results/uncertainty` |
| `results/paper/test_error_by_bucket.csv` | 40 | `dataset, model, bucket, n_engines, mean_signed_error, rmse` | `/accuracy` | `/v1/results/accuracy` |
| `results/paper/worst_test_engines.csv` | 80 | `dataset, model, rank, engine, true_rul, pred_seed_mean, error` | `/accuracy` | `/v1/results/worst-engines` |
| `results/paper/worst_engine_overlap.csv` | 2 | `dataset, top_k, shared_by_all_4_models, n_shared` | `/accuracy` | `/v1/results/worst-engines` |
| `results/paper/raw_coverage_by_bucket.csv` | 24 | `dataset, model, bucket, n_windows, raw_coverage, raw_width` | `/uncertainty` | `/v1/results/uncertainty/raw-by-bucket` |
| `results/paper/val_coverage_engine_weighted.csv` | 8 | `dataset, model, val_heldout_pooled_windows, val_heldout_engine_weighted` | `/uncertainty` | `/v1/results/uncertainty/raw-by-bucket` |
| `results/paper/lgbm_quantile_check.csv` | 12 | `variant, alpha, best_iteration, val_pinball, val_share_below, test_share_below, n_distinct_val_predictions, max_val_prediction` | `/uncertainty` | `/v1/results/uncertainty` |
| `results/paper/lgbm_best_iterations.csv` | 70 | `dataset, seed, alpha, best_iteration` | `/uncertainty` | `/v1/results/uncertainty` |
| `results/paper/test_coverage_above_cap.csv` | 8 | `dataset, model, n_engines_above_cap, after_coverage_above_cap` | `/uncertainty` | `/v1/results/uncertainty` |
| `results/paper/test_upper_bounds.csv` | 8 | `dataset, model, max_test_point, max_test_upper_raw, max_test_upper_after` | `/uncertainty` | `/v1/results/uncertainty` |
| `results/paper/val_engine_rmse.csv` | 160 | `dataset, model, val_engine, rmse_seed_mean_pred` | Reference / `/accuracy` | *(optional detail)* |
| `results/paper/val_residuals.csv` | 8 | `dataset, model, val_resid_mean, val_resid_std` | `/accuracy` | `/v1/results/accuracy` |

---

## 6. Attribution & Sensor Files (`results/phase7/`, `phase8/`, `phase11/occlusion/`)

### `results/phase7/permutation_importance.csv` (740 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `seed` (`int64`), `feature` (`str`), `kind` (`str`), `baseline_rmse` (`float64`), `importance_mean` (`float64`), `importance_std` (`float64`)
- **Used by Page:** `/attribution`
- **Endpoint:** `GET /v1/results/attribution/global`

### `results/phase7/stability.csv` (92 rows) & `results/phase7/stability_flags.json`
- **Columns (`stability.csv`):** `dataset` (`str`), `scope` (`str`), `a` (`str`), `b` (`str`), `kendall_tau` (`float64`), `top5_overlap` (`float64`)
- **Keys (`stability_flags.json`):** `FD001`, `FD003` -> `{identical_ranking_all_models, rankings}`
- **Used by Page:** `/attribution`
- **Endpoint:** `GET /v1/results/attribution/stability`

### `results/phase7/component_importance.csv` (68 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `component` (`str`), `importance_mean` (`float64`), `std_over_seeds` (`float64`)
- **Used by Page:** `/attribution`
- **Endpoint:** `GET /v1/results/attribution/components`

### `results/phase7/local_examples.csv` (444 rows)
- **Columns:** `dataset` (`str`), `model` (`str`), `seed` (`int64`), `example` (`str`), `test_unit` (`int64`), `true_rul` (`float64`), `pred_rul` (`float64`), `rank` (`int64`), `feature` (`str`), `kind` (`str`), `delta_cycles` (`float64`), `in_top_k` (`bool`)
- **Used by Page:** `/attribution`
- **Endpoint:** `GET /v1/results/attribution/local`

### `results/phase8/sensor_trends.csv` (31 rows) & `sensor_change_by_engine.csv` (200 rows)
- **Columns (`sensor_trends.csv`):** `dataset` (`str`), `sensor` (`str`), `spearman_vs_rul` (`float64`), `median_change` (`float64`), `frac_engines_rising` (`float64`), `n_engines` (`int64`)
- **Used by Page:** `/attribution` (Sensor reference table)
- **Endpoint:** `GET /v1/sensors`

---

## 7. Knowledge Base & Retrieval (`results/phase8/`, `results/phase9/`, `data/knowledge_base/`)

### `results/phase8/kb_stats.json` & `data/knowledge_base/SOURCES.md`
- **Keys (`kb_stats.json`):** `chunk_tokens`, `chunks` (162), `chunks_above_max_tokens`, `chunks_below_min_tokens`, `chunks_local_only` (27), `chunks_per_document` (13 docs), `chunks_shared` (135), `chunks_without_doc_id`, `documents` (13), `documents_local_only` (2), `smoke`, `tag_coverage`, `token_counter`, `tokens_max`, `tokens_median`, `tokens_min`
- **Used by Page:** `/retrieval`, `/verification`
- **Endpoint:** `GET /v1/kb/stats`, `GET /v1/kb/documents`

### `data/knowledge_base/processed/chunks.jsonl` (135 rows) & `chunks_local.jsonl` (27 rows)
- **Keys:** `chunk_id`, `component_tags`, `doc_id`, `doc_type`, `fault_mode_tags`, `license`, `local_only`, `n_tokens`, `page`, `section`, `sensor_tags`, `source_url`, `tag_review_status`, `text`, `text_sha256`, `title`
- **Used by Page:** `/retrieval`, `/explanations`, `/explanations/spot-check`, `ChunkDrawer`
- **Endpoint:** `GET /v1/chunks`, `GET /v1/chunks/{chunk_id}`

### `results/phase9/retrieval_metrics.csv` (15 rows) & `retrieval_paired.csv` (10 rows)
- **Columns (`retrieval_metrics.csv`):** `mode` (`str`), `metric` (`str`), `mean` (`float64`), `ci_low` (`float64`), `ci_high` (`float64`), `n_queries` (`int64`)
- **Columns (`retrieval_paired.csv`):** `comparison` (`str`), `metric` (`str`), `mean_diff` (`float64`), `ci_low` (`float64`), `ci_high` (`float64`), `ci_excludes_zero` (`bool`)
- **Used by Page:** `/retrieval`, `/verification`
- **Endpoint:** `GET /v1/results/retrieval/metrics`

### `results/phase9/example_retrievals.jsonl` (24 rows)
- **Keys:** `dataset`, `example`, `health_state`, `mode`, `model`, `predicted_rul`, `queries`, `retrieved`, `seed`, `test_unit`, `top_sensors`, `true_rul`
- **Used by Page:** `/retrieval`
- **Endpoint:** `GET /v1/results/retrieval/examples`

### `data/knowledge_base/gold_retrieval.jsonl` (20 rows) & `results/phase9/gold_review_pool.csv` (148 rows)
- **Keys (`gold_retrieval.jsonl`):** `qid`, `query`, `relevant`, `status`, `verified_by_human` (all `false`)
- **Columns (`gold_review_pool.csv`):** `qid`, `query`, `chunk_id`, `found_by`, `text_start`, `relevant_yes_no`
- **Used by Page:** `/retrieval`
- **Endpoint:** `GET /v1/results/retrieval/gold`

---

## 8. Explanations, Spot-Check & Axis 3 Relevance (`results/phase10/`, `results/phase11/`, `results/phase12/`)

### `results/phase10/explanations/*.json` (17 files)
- **Keys:** `dataset`, `model`, `seed`, `unit_id`, `rul_pred`, `rul_lo`, `rul_hi`, `health_state`, `top_sensors`, `queries`, `retrieved`, `validator`, `llm`, `disclaimer`, `status`, `summary`, `findings`, `caveats`, `citations`
- **Used by Page:** `/explanations`, `/explanations/spot-check`
- **Endpoint:** `GET /v1/explanations`, `GET /v1/explanations/{dataset}/{model}/{seed}/{unit_id}`

### `results/phase10/summary.csv` (17 rows) & `results/phase10/failures.jsonl` (11 rows)
- **Columns (`summary.csv`):** `file`, `dataset`, `model`, `seed`, `unit_id`, `status`, `attempts`, `validator_passed`, `n_findings`, `n_citations`, `errors`, `provider`, `llm_model`, `prompt_version`, `latency_s`, `summary`
- **Keys (`failures.jsonl`):** `dataset`, `llm`, `model`, `seed`, `unit_id`, `validator`
- **Used by Page:** `/explanations`, `/verification`
- **Endpoint:** `GET /v1/results/explanations/summary` *(note: NEVER expose `phase10/summary.json` `pass_rate`)*

### `results/phase10/spot_check.csv` (17 rows — **UI-writable via PUT**)
- **Columns:** `file`, `dataset`, `model`, `unit_id`, `status`, `summary`, `citations_valid`, `reasoning_acceptable`, `notes`
- **Used by Page:** `/explanations/spot-check`
- **Endpoint:** `GET /v1/spot-check`, `PUT /v1/spot-check`

### `results/phase11/relevance_summary.csv` (36 rows)
- **Columns:** `dataset`, `model`, `metric`, `mean`, `ci_low`, `ci_high`, `n_pairs`
- **Used by Page:** `/relevance`, `/`, `/summary`, `/verification`
- **Endpoint:** `GET /v1/results/relevance`

### `data/knowledge_base/relevance_labels.csv` (40 rows — **UI-writable via PUT**, first write creates `relevance_labels_before_edit.csv`)
- **Columns:** `dataset`, `model`, `unit`, `query`, `chunk_id`, `chunk_text`, `label_0_1_2`, `notes`
- **Used by Page:** `/relevance`
- **Endpoint:** `GET /v1/relevance-labels`, `PUT /v1/relevance-labels`, `POST /v1/relevance/rerun`

### `results/phase11/axis3_summary.csv` (24 rows), `axis3_paired.csv` (36 rows), `axis3_overlap.csv` (12 rows)
- **Used by Page:** `/relevance`, `/verification`
- **Endpoint:** `GET /v1/results/axis3`

### `results/phase12/three_axis.csv` (8 rows) & `results/phase12/axis1_verdicts.csv` (6 rows)
- **Used by Page:** `/`, `/accuracy`, `/uncertainty`, `/training`, `/summary`, `/verification`
- **Endpoint:** `GET /v1/results/overview`

---

## 9. Existing FastAPI Contract (`docs/openapi_v0.3.0.json` vs `src/engineiq/service/app.py`)
- `docs/openapi_v0.3.0.json` lists 4 routes (`/v1/health`, `/v1/engines`, `/v1/predict`, `/v1/explain`).
- `src/engineiq/service/app.py` already has 4 additional routes added after v0.3.0 OpenAPI generation:
  - `GET /v1/explanations`
  - `GET /v1/explanations/{dataset}/{model}/{seed}/{unit_id}`
  - `GET /v1/chunks`
  - `GET /v1/chunks/{chunk_id}`
- Phase F1 will extend `src/engineiq/service/app.py` to v0.4.0 cleanly, preserve all 8 existing endpoints, and export `docs/openapi_v0.4.0.json`.
