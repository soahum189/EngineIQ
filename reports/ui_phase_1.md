# Phase F1 Report: Results API v0.4.0 (`reports/ui_phase_1.md`)

## 1. What Was Built
- **`src/engineiq/service/results_store.py`**: Whitelisted (`WHITELIST`, `FIGURE_WHITELIST`), mtime-keyed `lru_cache` CSV/JSON/JSONL/NPZ/Markdown readers, typed Pydantic response/request models (`extra="forbid"`), `source_file` and `generated_at` envelopes on every results response, server-side downsampling (cap `5,000` points) on `/v1/results/predictions/{dataset}/{model}/{seed}`, 404 on unknown dataset/model/seed/unit/figure id, 503 with exact `python tasks.py ...` instructions when results files are missing, strict separation ensuring `results/phase10/summary.json` `pass_rate` and `train_seconds` are never exposed, plus locked write handlers for `/v1/spot-check`, `/v1/relevance-labels` (creating `relevance_labels_before_edit.csv` on first write and recording `human_reviewed` only on changed rows), and `/v1/relevance/rerun` (`_RERUN_LOCK` 409 contention guard).
- **`src/engineiq/service/routes_results.py`**: All Section 5.2 GET routes + Section 5.3 GET/PUT/POST routes with `ETag` and `Cache-Control` headers (`public, max-age=60` for static read endpoints; `no-store` for editable/verification/rerun endpoints).
- **`src/engineiq/service/app.py`**: Bumped FastAPI version to `0.4.0`, preserved all existing v0.3.0 routes (`/v1/health`, `/v1/engines`, `/v1/predict`, `/v1/explain`, `/v1/explanations*`, `/v1/chunks*`), added configurable CORS (`ENGINEIQ_CORS_ORIGINS`, default `http://localhost:5173,http://127.0.0.1:5173`), mounted `routes_results.router`, and added optional `/app` static SPA serving when `frontend/dist/` exists.
- **`docs/openapi_v0.4.0.json`**: Exported full OpenAPI 3.1.0 specification (`40` API paths).
- **`tests/unit/test_results_api.py`**: Real-data coverage for all 32 read endpoints, Section 3.2 sanity anchors, downsampling verification, path-traversal/404 rejection, 503 missing-file hint, OpenAPI v0.4.0 snapshot test, and isolated `tmp_path` write/backup/rerun/409-lock tests.

## 2. Exact Commands Run
- `$env:PYTHONUTF8="1"; .venv\Scripts\python.exe -c "import json; from pathlib import Path; from engineiq.service.app import app; Path('docs/openapi_v0.4.0.json').write_text(json.dumps(app.openapi(), indent=2), encoding='utf-8')"` -> exited 0
- `$env:PYTHONUTF8="1"; .venv\Scripts\python.exe -m mypy src/engineiq/service/results_store.py src/engineiq/service/routes_results.py src/engineiq/service/app.py` -> `Success: no issues found in 3 source files`
- `$env:PYTHONUTF8="1"; .venv\Scripts\python.exe tasks.py test` -> exited 0 (`124 passed`: 117 existing + 7 new API tests)

## 3. Acceptance Criteria (Gate F1)
| Criterion | Result | Evidence |
| --- | --- | --- |
| All new endpoints return valid typed JSON (`extra="forbid"`) on real data | **PASS** | `test_all_read_endpoints_real_data`, `test_overview_honesty_and_sanity_anchors` |
| Existing endpoints & 117 baseline tests still pass | **PASS** | `tasks.py test`: `124 passed`, 0 failed |
| OpenAPI v0.4.0 exported and snapshot-tested | **PASS** | `docs/openapi_v0.4.0.json` + `test_openapi_v040_snapshot` |
| `mypy` clean on new/modified service modules | **PASS** | `Success: no issues found in 3 source files` |
| Write endpoints (`spot-check`, `relevance-labels`, `relevance/rerun`) validated + create backup cleanly | **PASS** | `test_spot_check_and_relevance_writes_isolated` (`tmp_path` isolated; frozen repo untouched) |
| Path traversal / arbitrary file paths rejected | **PASS** | `test_no_file_path_accepted_and_404_on_unknown_ids` |

## 4. Screenshots
- Not applicable in Phase F1 (backend API only).

## 5. Deviations & Repo Notes
- `models_store/` stores metadata at `models_store/{dataset}/{model}/{seed}/metadata.json` (plus `models_store/_smoke/...`), and LightGBM metadata uses `best_iteration_point` and `sanity_check_only.val_rmse_capped` rather than `param_count`/`best_epoch`/`epochs_run`. `RunMetadataRow` models these fields optionally (`int | None`) so all 40 runs parse uniformly.
- `results/phase9/example_retrievals.jsonl` stores `top_sensors` entries as `[feature, delta_cycles]` 2-tuples; normalized into `TopSensorDelta(feature, delta_cycles)` in `get_retrieval_examples()`.

## 6. Open Issues
- None. Proceed to **Phase F2**: Frontend scaffold (`frontend/`), design system tokens + self-hosted fonts, NoticeBar A/B/C, `Footer`, `SourceCaption`, API status indicator, typed API client (`openapi-typescript` + `zod`), and `Verification` page (`/verification`).
