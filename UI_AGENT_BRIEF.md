# 0. MISSION

Build a **standalone, polished web frontend** for EngineIQ that presents everything the project has produced, truthfully and clearly: predictions with intervals, the three-axis comparison, attribution, retrieval, grounded explanations, the relevance study, and reproducibility evidence.

EngineIQ is an explainable remaining-useful-life (RUL) study on **simulated** NASA C-MAPSS turbofan data (FD001, FD003), with four models (LSTM, GRU, CNN-LSTM, LightGBM), calibrated 90% intervals, sensor attribution, and RAG-grounded LLM explanations checked by a validator (R1 to R7).

**A Streamlit UI already exists and is verified** (`src/engineiq/dashboard/`, 11 routes, 117 tests passing). Do **not** touch, delete or regress it. It stays as the fallback. This task builds a **new, separate frontend** in `frontend/` that talks only to the FastAPI service, so it can later be handed to a frontend team.

The frontend's job is **communication without exaggeration**. The headline result is a null result on accuracy; the UI must never make it look like a leaderboard.

---

# 1. HARD RULES (read twice)

1. **Frozen data.** Never retrain models. Never modify `results/`, `results_baseline_v1/`, `configs/`, `prompts/`, `data/`, `models_store/`, or `src/engineiq/rag/validate.py`. The **only** two files the UI may write are `results/phase10/spot_check.csv` and `data/knowledge_base/relevance_labels.csv`, and only through the dedicated write endpoints in section 5.3, with a timestamped backup before the first write (as the Streamlit UI already does with `relevance_labels_before_edit.csv`).
2. **No invented numbers.** Every number on screen comes from a results file via the API. The browser may format, sort and filter. Any value computed in the browser must carry a "derived in UI" tooltip and a unit test.
3. **Never name an accuracy winner.** No "best", no medals, no rank badges, no green/red winner highlighting on RMSE. Use "not distinguishable" where paired tests say so. Colors identify **models**, never quality.
4. **Three mandatory notices must be visible on every page** (persistent, not dismissible for the session):
   - **Notice A (simulated prototype):** "Research prototype on simulated C-MAPSS data. Not for maintenance or safety decisions."
   - **Notice B (labels):** "Relevance labels were assigned by an LLM (single annotator) and are not human-reviewed." Show it on every page that displays Axis 3 or relevance results, and in the global footer.
   - **Notice C (validator):** "The validator checks that cited sources exist and were retrieved and that numbers match. It does not verify that the reasoning is correct." Show it on every page that displays an explanation.
5. **Never quote** `results/phase10/summary.json` `pass_rate` (it mixes debug-era failures) and never display `train_seconds` as speed (it includes laptop sleep). Hide `train_seconds`, or label it "wall-clock incl. sleep, not a speed".
6. **Always show an interval next to any predicted RUL.** Never show a bare number. The displayed interval must contain the displayed prediction (the API already guarantees this).
7. **Show uncertainty about the evidence too:** display `n` next to any rate or mean that rests on a small sample (for example "n = 10 pairs per model", "about 25 end-of-life test engines").
8. **Offline by default.** The demo laptop may have no internet. No CDN scripts, no Google Fonts, no analytics, no external network calls. Bundle everything (self-host fonts via `@fontsource`).
9. **Local-only knowledge-base chunks** (27 of 162, from sources whose license forbids redistribution) may be shown inside the running app but must be marked "local only" and **excluded from every export** (CSV, bundle, printable summary).
10. **Source map on every chart and table.** Each shows a caption with: what it shows, the exact source file path, and one honest caveat.
11. **Stop on failed gates.** If an acceptance gate fails, write `reports/ui_phase_N_FAILURE.md` and stop. Do not paper over a failure with placeholder data.
12. **Secrets never enter the repo.** The frontend needs none. Ship `.env.example` with `VITE_API_BASE` only.

---

# 2. LOCKED DECISIONS

| Topic          | Decision                                                                                                                                                       |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Frontend stack | **React 18 + TypeScript (strict) + Vite**, a static SPA (no SSR needed)                                                                                        |
| Styling        | Tailwind CSS with design tokens in CSS variables; headless accessible primitives (Radix UI / shadcn-style components copied into the repo)                     |
| Routing        | React Router (data router), route-level code splitting                                                                                                         |
| Server state   | TanStack Query (caching, retries, stale-while-revalidate)                                                                                                      |
| Tables         | TanStack Table; virtualize anything over about 200 rows                                                                                                        |
| Charts         | **Apache ECharts** (error bars, heatmaps, calibration plots, custom series) wrapped in a small typed component library. No chart image generation server-side. |
| API typing     | Generate TypeScript types from the exported OpenAPI (`openapi-typescript`); validate responses at the boundary with `zod`                                      |
| Backend        | Extend the existing FastAPI service to **v0.4.0** with read-only results endpoints (section 5). Existing endpoints stay unchanged and compatible.              |
| Serving        | `npm run build` -> `frontend/dist/`, optionally mounted by FastAPI at `/app`. Dev: Vite on port 5173 with CORS to the API on 8000.                             |
| Testing        | Vitest + Testing Library, MSW (fixtures captured from the **real** API), Playwright smoke tests, axe accessibility checks                                      |
| Platform       | Works on Windows (commands in `cmd`), Chrome and Edge latest. Desktop-first (1280 px and up), usable on a tablet, read-only on mobile.                         |

---

# 3. CONTEXT THE AGENT MUST KNOW

## 3.1 The data and models (facts, do not re-derive)

- Datasets: FD001 (one fault mode, HPC degradation) and FD003 (two fault modes, HPC and fan; **no per-engine fault labels**, so never claim a fault mode for an engine). Both single operating condition. Simulated, not real flight data.
- Models: `lstm`, `gru`, `cnn_lstm`, `lightgbm`. Seeds 42 to 46 for neural models; LightGBM is deterministic (one run per dataset). 40 runs, 0 failed.
- Label: RUL capped at 125. Window 30 cycles. Official test = last window of each of 100 test engines per dataset against the official raw RUL (up to about 145). The service only predicts **official test engines**, seed-42 models by default.
- Health states: Healthy RUL > 100; Warning 30 <= RUL <= 100; Critical RUL < 30.
- Sensors: s1 to s21. Flat sensors dropped. Component vocabulary: Fan, LPC, HPC, Core, LPT, Combustor, Engine_level, Cooling. **The sensor-to-component map is unreviewed**; low-confidence sensors: s6, s10, s12, s15, s17. Show this warning wherever component roll-ups appear.
- Attribution sign convention (occlusion): `delta = prediction_with_feature_replaced_by_mean - original_prediction`. A **negative** delta means the feature was pushing the predicted RUL **up**. Always translate this to words in the UI ("pushing RUL up / down by N cycles").

## 3.2 Sanity anchors (read real values from the API; use these only to verify the UI)

Official-test RMSE [95% CI], mean over 5 seeds (values may differ in the last decimal between files; always read from the CSV):

| Dataset | Model    | RMSE [95% CI]        | NASA score |
| ------- | -------- | -------------------- | ---------- |
| FD001   | CNN-LSTM | 14.90 [12.54, 17.12] | 392.8      |
| FD001   | GRU      | 14.83 [12.45, 17.02] | 361.1      |
| FD001   | LightGBM | 14.18 [11.72, 16.60] | 309.6      |
| FD001   | LSTM     | 14.82 [12.59, 16.91] | 361.2      |
| FD003   | CNN-LSTM | 14.14 [11.99, 16.37] | 351.9      |
| FD003   | GRU      | 14.20 [11.87, 16.49] | 335.9      |
| FD003   | LightGBM | 14.16 [11.91, 16.56] | about 372  |
| FD003   | LSTM     | 14.58 [12.45, 16.68] | about 347  |

Other anchors: 90% coverage after conformal widening on held-out validation 0.882 to 0.903; official test (raw labels) neural FD001 0.852 to 0.863, FD003 0.829 to 0.851, LightGBM 0.803 and 0.765; 11 of 100 (FD001) and 15 of 100 (FD003) test engines have true RUL above the cap; knowledge base 13 documents, 162 chunks (135 shareable, 27 local-only); 17 saved explanations; 10 of 10 unseen engines passed validator R1 to R7 for prompt `explain_v4` (GRU, seed 42, n = 10: never call it "reliable"); relevance labels: 40 pairs (10 per model), LLM-assigned.

## 3.3 Known quirks to handle

- `RESULTS.md` contains a cp1252 `±` character: read with UTF-8 and fall back to cp1252 on the server; serve as UTF-8.
- LightGBM FD003 live predictions can differ from the saved results by 0.2 to 1.4 cycles depending on the machine. Show a small info tooltip on live LightGBM FD003 predictions.
- Live `/v1/explain` generation on a CPU takes **30 to 120 seconds**. Cache-first. The UI must show a progress state, allow cancel, use a 300 s timeout, and prevent duplicate submissions.
- `/v1/explain` returns 503 when there is no saved explanation and no reachable LLM. This is a normal state, not a crash: show the prediction (from `/v1/predict`) and an explanatory message.
- Two files in the repo are named `app.py` (FastAPI service and Streamlit dashboard). Do not confuse them.

---

# 4. FIRST: RECONNAISSANCE (Phase F0, no code yet)

Read, do not guess. Read these files and produce `docs/UI_DATA_CONTRACT.md`:

1. `docs/openapi_v0.3.0.json` and `src/engineiq/service/app.py`
2. `src/engineiq/dashboard/data_access.py`, `charts.py`, `components.py`, `ui_check.py`, and every page module (the Streamlit UI is the **feature-parity baseline**)
3. Run `python tasks.py ui-check` and record its file list (it checks 44 files, 162 chunks, 17 explanations, 30 training logs)
4. Every file under `results/`, `data/knowledge_base/`, `configs/`, `docs/`: list **path, columns (for CSV), keys (for JSON), row count**

The contract document must have one table per file: path, columns with types, row count, which page uses it, and which endpoint will serve it. Where this prompt and the repo disagree, **the repo wins**; record the difference in `reports/ui_phase_0.md`.

**Gate F0:** `UI_DATA_CONTRACT.md` covers every file the Streamlit UI reads; a parity matrix maps each of the 11 Streamlit routes to a planned page.

---

# 5. BACKEND: RESULTS API v0.4.0 (Phase F1)

The frontend must not read files. Add a read-only results layer to the existing service. Put it in new modules (`src/engineiq/service/routes_results.py`, `results_store.py`) and include the router in `app.py` without altering existing routes.

## 5.1 Design rules

- **Whitelist** of files, defined once in `results_store.py`. A request can never name a path. No path traversal is possible by construction.
- Parse with pandas/json once, cache with `lru_cache` keyed on file mtime, return **typed pydantic models** (no raw `dict` responses), `extra="forbid"`.
- Add `ETag` and `Cache-Control` for static results; `GET` only (except 5.3).
- Every response includes `source_file` (relative path) and `generated_at` (file mtime) so the UI can show the source map.
- Errors: 404 unknown id, 503 missing results file (`detail` says which file and which `python tasks.py ...` command produces it).
- CORS: configurable via env `ENGINEIQ_CORS_ORIGINS`, default `http://localhost:5173,http://127.0.0.1:5173`.
- Export an updated `docs/openapi_v0.4.0.json`; add a **snapshot test** so the contract cannot change silently.

## 5.2 Read endpoints

| Method | Path                                                                      | Serves                                                                                                                         | Source files                                                                                   |
| ------ | ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| GET    | `/v1/meta`                                                                | project name, version, dataset list, model list, seeds, caps, thresholds, notices text, git SHA if available, data fingerprint | configs + run metadata                                                                         |
| GET    | `/v1/results/overview`                                                    | the computed three-axis summary and verdict strings                                                                            | `phase12/three_axis.csv`, `axis1_verdicts.csv`                                                 |
| GET    | `/v1/results/report`                                                      | `RESULTS.md` text (UTF-8 normalized)                                                                                           | `RESULTS.md`                                                                                   |
| GET    | `/v1/results/accuracy?dataset=&label=raw\|capped`                         | RMSE, MAE, NASA, bucketed RMSE with CIs                                                                                        | `phase5/accuracy_table.csv`, `results/paper/test_error_by_bucket.csv`                          |
| GET    | `/v1/results/accuracy/pairwise?dataset=&split=val\|test_raw\|test_capped` | paired bootstrap differences, CI, distinguishable flag                                                                         | `phase5/pairwise_tests.csv`                                                                    |
| GET    | `/v1/results/predictions/{dataset}/{model}/{seed}?split=val\|test`        | per-window or per-engine truth, prediction, unit, end cycle; **downsample on the server**, max 5,000 points                    | `phase5/predictions/*.npz`, `truth_*.npz`                                                      |
| GET    | `/v1/results/worst-engines?dataset=`                                      | worst test engines and cross-model overlap                                                                                     | `results/paper/worst_test_engines.csv`, `worst_engine_overlap.csv`                             |
| GET    | `/v1/results/uncertainty?dataset=&split=&level=`                          | coverage and width before and after conformal widening, critical-bucket metrics                                                | `phase6/uncertainty_table.csv`, `per_run_conformal.csv`                                        |
| GET    | `/v1/results/uncertainty/raw-by-bucket`                                   | raw coverage by true-RUL bucket                                                                                                | `results/paper/raw_coverage_by_bucket.csv`, `val_coverage_engine_weighted.csv`                 |
| GET    | `/v1/results/intervals/{dataset}/{model}/{seed}/{unit}`                   | center, lo, hi (80/90/95) across the engine's windows with true RUL and cycle                                                  | `phase6/predictions/*.npz`                                                                     |
| GET    | `/v1/results/attribution/global?dataset=&model=`                          | permutation importance mean and std per feature (seed-averaged and per seed)                                                   | `phase7/permutation_importance.csv`                                                            |
| GET    | `/v1/results/attribution/stability`                                       | Kendall tau (cross-model, cross-seed), top-5 agreement, flags                                                                  | `phase7/stability.csv`, `stability_flags.json`                                                 |
| GET    | `/v1/results/attribution/components?dataset=&model=`                      | component roll-up with the "unreviewed map" flag                                                                               | `phase7/component_importance.csv`, `configs/sensor_to_component.yaml`                          |
| GET    | `/v1/results/attribution/local`                                           | occlusion examples                                                                                                             | `phase7/local_examples.csv`                                                                    |
| GET    | `/v1/sensors`                                                             | sensor id, symbol, description, unit, component, mapping confidence, trend toward failure                                      | `data/knowledge_base` sensor reference, `sensor_to_component.yaml`, `phase8/sensor_trends.csv` |
| GET    | `/v1/kb/stats`                                                            | counts, chunk length stats, license table                                                                                      | `phase8/kb_stats.json`, `SOURCES.md`                                                           |
| GET    | `/v1/kb/documents`                                                        | documents with license and redistribute flag                                                                                   | `SOURCES.md`                                                                                   |
| GET    | `/v1/chunks`, `/v1/chunks/{chunk_id}`                                     | **already exist**, keep; add `local_only` to the schema if missing                                                             | `chunks*.jsonl`                                                                                |
| GET    | `/v1/results/retrieval/metrics`                                           | Recall@1/3/5, MRR, nDCG@5 for BM25, dense, RRF with CIs; paired differences                                                    | `phase9/retrieval_metrics.csv`, `retrieval_paired.csv`                                         |
| GET    | `/v1/results/retrieval/examples`                                          | the 24 example retrievals: query, sub-queries, ranked chunks with dense rank, BM25 rank, RRF score                             | `phase9/example_retrievals.jsonl`                                                              |
| GET    | `/v1/results/retrieval/gold`                                              | gold set status (all `verified_by_human: false`)                                                                               | `gold_retrieval.jsonl`, `gold_review_pool.csv`                                                 |
| GET    | `/v1/explanations`, `/v1/explanations/{dataset}/{model}/{seed}/{unit_id}` | **already exist**, keep                                                                                                        | `phase10/explanations/*.json`                                                                  |
| GET    | `/v1/results/explanations/summary`                                        | counts by status, failures log, prompt versions (**never** the raw `pass_rate`)                                                | `phase10/summary.csv`, `failures.jsonl`                                                        |
| GET    | `/v1/results/axis3`                                                       | sensor_hit@5, tag precision (flagged "circular, saturated"), overlap, paired                                                   | `phase11/axis3_*.csv`                                                                          |
| GET    | `/v1/results/relevance`                                                   | mean label, share >= 1, share = 2 with bootstrap CIs and n                                                                     | `phase11/relevance_summary.csv`                                                                |
| GET    | `/v1/results/runs`                                                        | the 40-run table: model, dataset, seed, params, best epoch, val metrics, no `train_seconds`                                    | `models_store/**/metadata.json`, `phase4` logs                                                 |
| GET    | `/v1/results/training-curves/{dataset}/{model}/{seed}`                    | per-epoch train and val loss                                                                                                   | `phase4` training logs                                                                         |
| GET    | `/v1/config`                                                              | read-only effective config (secrets stripped)                                                                                  | `configs/base.yaml`                                                                            |
| GET    | `/v1/verify`                                                              | the `ui-check` result as JSON: each required file, status OK/MISSING, counts, API health, test-count note                      | same logic as `ui_check.py`                                                                    |
| GET    | `/v1/figures` and `/v1/figures/{id}`                                      | list and serve the existing PNG figures (whitelisted ids, not paths)                                                           | `phase5` plots, `results/paper` figures                                                        |

## 5.3 The only write endpoints

| Method  | Path                   | Behavior                                                                                                                                                                                                               |
| ------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GET/PUT | `/v1/spot-check`       | read all rows / save one row's `reasoning_acceptable` (yes/no) and `notes`; keeps the existing file format; never overwrites other rows                                                                                |
| GET/PUT | `/v1/relevance-labels` | read the 40 rows / save one row's `label_0_1_2` (0, 1 or 2) and `notes`; writes a backup `relevance_labels_before_edit.csv` on first write; sets the notes cell to `human_reviewed` only when a human changed that row |
| POST    | `/v1/relevance/rerun`  | runs the existing `eval_relevance` and returns the new summary; refuse if a run is already in progress                                                                                                                 |

Validate inputs strictly (enum labels, length limits). Return the updated row.

**Gate F1:** all new endpoints return valid typed JSON on the real data; the old endpoints and the 117 existing tests still pass; OpenAPI v0.4.0 exported and snapshot-tested; `mypy` clean on new modules; one test per endpoint with real fixtures; a test proving no endpoint accepts a file path.

---

# 6. FRONTEND ARCHITECTURE

## 6.1 Repository layout

```
frontend/
  package.json  vite.config.ts  tsconfig.json  tailwind.config.ts  playwright.config.ts
  .env.example                       # VITE_API_BASE=http://127.0.0.1:8000
  public/
  src/
    main.tsx  App.tsx  routes.tsx
    api/        client.ts  schema.d.ts (generated)  zod.ts  hooks/ (one hook per endpoint)
    design/     tokens.css  theme.ts  Button Card Badge Tabs Tooltip Drawer Dialog Table Skeleton ...
    charts/     BaseChart.tsx  ForestPlot  CalibrationPlot  Heatmap  DivergingBars  IntervalFan
                Scatter  GroupedBars  LearningCurve  PipelineDiagram(SVG)
    components/ Shell  Sidebar  TopBar  NoticeBar  Footer  SourceCaption  StatusChip  HealthBadge
                IntervalValue  CitationChip  ChunkDrawer  EngineSelector  Glossary  ExportMenu  EmptyState  ErrorState
    pages/      Overview  Accuracy  Uncertainty  Attribution  Retrieval  Explanations  Relevance
                Training  Export  Printable  Verification  Presenter
    lib/        format.ts  health.ts  csv.ts  download.ts  a11y.ts  derived.ts
    test/       fixtures/ (captured from the real API)  msw/  setup.ts
  e2e/          one Playwright spec per route
```

## 6.2 Data handling

- One hook per endpoint (`useAccuracy`, `useUncertainty`, ...), each validating with zod, with sensible `staleTime` (results are static: long; live predict/explain: none).
- Loading = skeletons shaped like the final content. Empty = explanation plus the command that produces the data. Error = message, endpoint, and a retry button.
- A global **API status** indicator (top bar) polls `/v1/health` every 15 s. If the API is down, the app shows a full-width banner with the exact command (`python tasks.py serve`) and keeps showing cached data.
- URL is the state: dataset, model, seed, unit, tab, and chart toggles live in query params so every view is **linkable and printable**.

## 6.3 Design system

- **Tone:** calm, scientific, high-contrast. No gradients on data, no 3D, no decorative animation (respect `prefers-reduced-motion`).
- **Color:** neutral surfaces; one accent. **Model colors are fixed app-wide** from the colorblind-safe Okabe-Ito palette (LSTM, GRU, CNN-LSTM, LightGBM) and are used only to identify models.
- **Health states:** Healthy / Warning / Critical use color **plus icon plus text**, never color alone.
- **Typography:** Inter (self-hosted) for UI, JetBrains Mono for ids, numbers in tables with `tabular-nums`.
- **Spacing and layout:** 4 px base grid, max content width 1280 px, sticky table headers, charts min height 320 px.
- **Dark and light themes** via CSS variables; persist the choice; charts follow the theme.
- **Accessibility:** WCAG 2.2 AA contrast, full keyboard navigation, visible focus rings, ARIA roles on charts with a data-table alternative ("View as table" toggle on every chart), skip link, screen-reader labels for badges.
- **Numbers:** format with `Intl.NumberFormat`; always show units (cycles); show 95% CIs as `[lo, hi]`; use the true minus sign.

## 6.4 Reusable building blocks (build these first)

- `SourceCaption({title, sourceFile, caveat, n})`: the mandatory caption under every chart and table.
- `IntervalValue({pred, lo, hi, level})`: renders "18.4 cycles (90% interval 12.1 to 25.0)".
- `HealthBadge({state})`, `StatusChip({status: ok|insufficient_evidence|unavailable})`.
- `CitationChip({chunkId})`: click opens `ChunkDrawer` with the chunk text, document title, page, license, source URL, tags, and a "local only" badge when applicable.
- `NoticeBar` (A, B, C) and `Footer` with the data fingerprint and API version.
- `ExportMenu`: CSV for tables, PNG/SVG for charts, always excluding local-only text, always appending the source file path.
- `Glossary` drawer: plain-language definitions (RUL, RMSE, NASA score, MC Dropout, conformal widening, coverage, interval width, occlusion, permutation importance, RRF, validator) each with one numeric example.

---

# 7. PAGES (information architecture)

Each page lists purpose, data, visuals, interactions, and honesty rules. Build exactly these 11 routes plus the Presenter mode. Navigation order tells the study's story.

### 7.1 Overview (`/`)

- **Headline panel** (text computed server-side from the data, never hand-written): the answer to the research question, which must say accuracy is not distinguishable.
- **Three-axis matrix**: rows = 4 models, columns = Axis 1 (test RMSE with CI), Axis 2 (90% coverage after widening, mean width), Axis 3 (mean relevance label with CI and n). **No ranking, no sorting by quality, no winner coloring.** Cells show value plus CI; a footer states "differences are within the confidence intervals".
- **KPI strip:** 40 runs, 0 failed, 2 datasets, 4 models, 5 seeds, 162 chunks, 17 saved explanations. Each KPI links to its page.
- **Pipeline diagram** (SVG, clickable steps): C-MAPSS windows, 4 models, prediction + interval + health, occlusion, query builder, hybrid retrieval, grounded LLM, validator, API, UI.
- **"What this study can and cannot claim"** card (from the limitations list).

### 7.2 Accuracy (Axis 1) (`/accuracy`)

- Controls: dataset, label basis (raw official vs capped), split (validation vs official test), seed aggregate or single seed.
- **Forest plot:** RMSE with 95% bootstrap CI per model, per dataset. Overlapping intervals are the point, so make overlap visible.
- **Table:** RMSE [CI], MAE, NASA score, bucketed RMSE (true RUL 0 to 30, 30 to 100, 100+). Note beside NASA score: "differences were not tested; do not rank on it".
- **Paired-difference matrix** (12 pairs): difference and CI, with a clear "not distinguishable" tag when the CI straddles zero; also show the validation result (3 of 12 pairs distinguishable on validation, none replicating on test) from the data.
- **Error structure:** signed error vs true RUL (arch shape), residual histogram, predicted vs true scatter (server-downsampled), per-engine RUL trajectory for a selected validation engine.
- **Worst engines** table and the cross-model overlap (all four models fail on the same engines).
- **Explainer panel:** why test RMSE exceeds validation RMSE (cap, raw vs capped labels, 20 vs 100 engines).

### 7.3 Uncertainty (Axis 2) (`/uncertainty`)

- Controls: dataset, model, split (held-out validation, test raw labels, test capped labels), nominal level (0.80, 0.90, 0.95).
- **Calibration chart:** nominal vs empirical coverage, before vs after conformal widening, with the 45 degree reference line.
- **Width chart:** mean interval width, and width for true RUL < 30. Add the note "a 30-cycle-wide interval near end of life spans the whole 0 to 30 range".
- **Capped vs raw labels** comparison (the label-ceiling artifact) with the counts of test engines above the cap (11 of 100, 15 of 100).
- **Raw MC Dropout coverage** (badly overconfident) by true-RUL bucket.
- **Interval fan chart:** for a selected engine, predicted RUL with 80/90/95 bands over cycles with the true RUL line.
- **Method note:** the LightGBM quantile failure (about 30% of labels equal the cap, so upper heads stuck at 125; fixed with `boost_from_average=False`; earlier LightGBM interval numbers are invalid and not used).
- Honesty: show binomial noise ("test coverage estimates carry about ±3 to 5 points with 100 engines").

### 7.4 Attribution (`/attribution`)

- Controls: dataset, model, aggregate over seeds or one seed.
- **Global permutation importance:** horizontal bars with std whiskers; a **sensor x model heatmap**.
- **Stability:** Kendall tau matrices (cross-model, cross-seed) and top-5 agreement. Note: LightGBM seed stability of 1.0 is uninformative (deterministic).
- **Component roll-up:** stacked bars by component, with a persistent warning "sensor-to-component map is unreviewed; low-confidence sensors: s6, s10, s12, s15, s17; do not read the Combustor result as evidence of fuel-side degradation".
- **Local occlusion examples:** diverging bars per sensor with the plain-words sign explanation.
- **Sensor reference table:** id, symbol, description, unit, component, confidence, trend toward failure (rising / falling).

### 7.5 Retrieval and Knowledge Base (`/retrieval`)

- **KB stats:** 13 documents, 162 chunks, chunk length distribution, license table, local-only count.
- **Chunk browser:** search (text, sensor symbol), filters (document, component, sensor, fault mode tags), virtualized list, click opens `ChunkDrawer`.
- **Retrieval metrics:** BM25, dense, RRF for Recall@1/3/5, MRR, nDCG@5 with CIs; paired differences. Statement derived from the data: "no paired interval excludes zero; do not claim RRF wins".
- **Example retrievals viewer:** pick one of 24 examples; show the main query, sub-queries, and the ranked chunks with dense rank, BM25 rank and RRF score.
- **Gold set status:** 20 draft questions, all `verified_by_human: false`; link to the review pool. Known weakness shown plainly (FD003 examples rarely retrieve the fan note).

### 7.6 Explanations (`/explanations`)

- **Engine picker** (dataset, model, test unit) calls `/v1/predict` then `/v1/explain` (cache-first). Show: predicted RUL with interval, `HealthBadge`, official true RUL (labelled "official test label"), top-3 sensors with sign in words, service notes.
- **Explanation card:** `StatusChip`, summary, **findings each with `CitationChip`s**, caveats, disclaimer, and an LLM provenance line (provider, model, prompt version, generated_at, `from cache`, attempts, latency).
- **Validator panel:** R1 to R7 as a checklist with pass/fail and error messages. Notice C directly beside it.
- **Cited evidence:** the retrieved chunks side by side with the findings; clicking a citation highlights the supporting chunk.
- **States:** generating (progress, elapsed seconds, cancel, "up to 2 minutes on CPU"), 503 (show prediction plus message), insufficient evidence, unavailable (failure shown with the validator errors).
- **Gallery** of the 17 saved explanations with status and prompt version filters. **Never** show an aggregate pass rate here; show counts by status and the documented "10 of 10 unseen engines (n = 10, one model, one seed)" with its caveat.
- **Human spot-check workflow** (`/explanations/spot-check`): one explanation at a time next to its cited chunks; buttons "reasoning acceptable: yes / no", a notes box, save, progress "x of 17 rated", keyboard shortcuts. This is the human task that is still pending; make it fast and pleasant.

### 7.7 Relevance study (Axis 3) (`/relevance`)

- Notice B pinned at the top.
- **Results:** per-model mean label, share rated >= 1 ("useful"), share rated 2 ("sufficient") with bootstrap CIs and `n = 10`; per-dataset breakdown. Statement from the data: "retrieval is almost always related but rarely sufficient on its own; no model ranking is claimed".
- **Automatic metrics** (sensor_hit@5, tag precision, overlap) shown as secondary with a flag: "tag precision is circular and saturated".
- **Label editor:** the 40 pairs as a table (query, chunk text, label 0/1/2 with rubric tooltip, notes), save per row, "Re-run relevance evaluation" button. Show how many rows are `human_reviewed`.

### 7.8 Training and reproducibility (`/training`)

- 40-run table (model, dataset, seed, parameters, best epoch, validation RMSE); learning curves; collapse-detector note (minimum validation-prediction std over all runs 38.0 cycles).
- Parameter counts, effective config (read-only), seeds, library versions, the commands to reproduce (`python tasks.py --list`), and test status (117 passed) shown as static text from `/v1/verify`, not as a live claim.
- `train_seconds` hidden or labelled "wall-clock incl. sleep".

### 7.9 Export and print (`/export`) and Printable summary (`/summary`)

- Download any table as CSV and any chart as PNG/SVG; each file embeds the source path. A "results bundle" (zip built in the browser) of the shareable tables.
- **Printable summary:** one A4-friendly page with the headline, the three-axis matrix, the four most important charts, the three notices, and the limitations list. Dedicated print stylesheet (`@media print`), no sidebar, page breaks controlled.
- Local-only chunk text is never included.

### 7.10 Verification (`/verification`)

- Data from `/v1/verify`: every required file with OK / MISSING, counts (44 files, 162 chunks, 17 explanations, 30 training logs), API version and health, OpenAPI snapshot status, and the data fingerprint. A red state explains exactly what is missing and the command to fix it.

### 7.11 Presenter mode (`/present`)

- A guided, keyboard-driven (arrow keys) walkthrough for a viva: 10 slides in story order (problem, data, models, accuracy null result, uncertainty and the cap, attribution, retrieval, explanation with citations, relevance and limits, what is next). Large type, one idea per slide, each slide embeds the live chart from the real data, notices always visible, an on-screen timer, and "exit" returns to the app.

### 7.12 Shell and global features

- Left sidebar (collapsible), top bar (dataset quick switch, API status, theme, glossary, print), global `NoticeBar`, footer (version, data fingerprint, "simulated prototype").
- Command palette (Ctrl+K) to jump to pages, engines and chunks.
- 404 and error boundary pages. Browser tab titles per page.

---

# 8. WORDING RULES

- Plain language first, jargon second with a tooltip. Example: "Coverage: of 100 true values, how many fall inside the interval. A 90% interval should cover about 90."
- Use "not distinguishable", never "no difference". Use "within the confidence interval", never "tied for first".
- Never write "state of the art", "best model", "reliable", "accurate enough for deployment", "100% pass".
- Every claim on screen is either a number from a file or a sentence generated from those numbers on the server. Hand-written copy is limited to definitions, captions, and caveats.

---

# 9. PHASES, GATES AND PRIORITIES

If time is short, ship in this order. **P0 is a complete, demo-able product on its own.**

| Phase | Build                                                                                     | Priority                        | Gate                                                                                                       |
| ----- | ----------------------------------------------------------------------------------------- | ------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| F0    | Reconnaissance and `UI_DATA_CONTRACT.md`                                                  | P0                              | Covers every file the Streamlit UI reads; parity matrix done                                               |
| F1    | Results API v0.4.0 (5.2 read endpoints)                                                   | P0                              | Section 5 gate                                                                                             |
| F2    | Scaffold, design system, shell, API client, notices, `SourceCaption`, `Verification` page | P0                              | App boots; notices visible on all routes; verification page green on real data; typecheck clean            |
| F3    | Overview, Accuracy, Uncertainty                                                           | P0                              | Numbers on screen equal the CSV values (parity test); CIs visible; no winner styling                       |
| F4    | Attribution, Retrieval and KB                                                             | P1                              | Chunk drawer works; local-only excluded from exports                                                       |
| F5    | Explanations (read-only), then spot-check and relevance write endpoints and editors       | P0 for read-only, P1 for writes | 503, generating, insufficient-evidence and failure states all demonstrable; write endpoints create backups |
| F6    | Training, Export, Printable summary, Presenter mode, Glossary, command palette            | P1/P2                           | Print preview is one clean A4 page; presenter mode runs offline                                            |
| F7    | Tests, a11y, performance, docs, packaging                                                 | P0 (core), P2 (extras)          | Section 10                                                                                                 |

Time-box guidance: F0 to F3 plus read-only Explanations is the minimum credible product. Do not start F6 until F3 and F5 pass their gates.

---

# 10. QUALITY BAR

- **Unit tests** (Vitest): formatters, health classification boundaries (30 and 100 belong to Warning), sign-to-words translation, CSV export (excludes local-only), derived-value helpers.
- **Parity tests:** for at least 30 displayed numbers (the section 3.2 anchors, coverage table, retrieval metrics, relevance means), assert the rendered text equals the API/CSV value.
- **Contract tests:** the frontend's generated types match `openapi_v0.4.0.json`; a snapshot test fails on any unannounced contract change.
- **Component tests:** states for every data page (loading, empty, error, success) using MSW fixtures **captured from the real API** (store under `src/test/fixtures/` with the capture date).
- **E2E (Playwright):** each route loads, shows notices A/B/C where required, has no console errors, and passes `axe` with no serious violations; one test per major interaction (engine picker, citation drawer, label save with backup, export).
- **Performance:** initial JS under 300 KB gzipped (route-split charts), Lighthouse performance >= 85 on the Overview in production build, no layout shift when charts load, tables with 600 rows scroll smoothly.
- **Lint and types:** ESLint, Prettier, `tsc --noEmit` in strict mode, zero warnings in CI.
- **Docs:** `frontend/README.md` (run in 5 commands on Windows `cmd`), `docs/UI_ARCHITECTURE.md`, `docs/UI_DATA_CONTRACT.md`, `docs/UI_WORDING_AND_NOTICES.md`.
- **Tasks:** add `python tasks.py ui2` (serves API plus the built SPA) and `python tasks.py ui2-dev` (Vite dev server); do not change existing tasks.

---

# 11. COMMANDS (Windows cmd, for the README the agent writes)

```bat
cd C:\Users\<you>\OneDrive\Desktop\engineiq
.venv\Scripts\activate.bat
set PYTHONUTF8=1

:: Terminal 1: API (v0.4.0)
python tasks.py serve

:: Terminal 2 (optional, live explanations; 30-120 s per CPU call)
ollama serve

:: Terminal 3: new frontend (dev)
cd frontend
npm install
npm run dev          :: http://127.0.0.1:5173

:: Production build served by the API
npm run build
python tasks.py ui2
```

Existing Streamlit UI keeps working: `python tasks.py dashboard`.

---

# 12. HUMAN-IN-THE-LOOP LIST (write into `reports/UI_BLOCKERS.md`)

- [ ] Human spot-check of the 17 saved explanations (currently 0 of 17 rated)
- [ ] Human review of the 40 LLM-assigned relevance labels (or keep Notice B)
- [ ] Review the sensor-to-component map (low-confidence: s6, s10, s12, s15, s17)
- [ ] Confirm the wording of the three notices with the project guide
- [ ] Run live explanation generation once with Ollama running, to see the generating state for real

---

# 13. REPORTING FORMAT AFTER EACH PHASE

Write `reports/ui_phase_N.md`: (1) what was built, (2) exact commands run, (3) each acceptance criterion with PASS or FAIL, (4) screenshots saved to `reports/ui_screens/` (from Playwright), (5) deviations from this prompt and why, (6) open issues. Commit with a clear message. If a gate failed, stop and ask.

---

# 14. DEFINITION OF DONE

- All 11 routes plus Presenter mode work against the real API, offline, on Windows.
- Feature parity with the 11 Streamlit routes is demonstrated in `reports/ui_phase_7.md`.
- Notices A, B and C are visible exactly where required; nothing on screen names an accuracy winner.
- Every number shown can be traced to a results file via its source caption; parity tests pass.
- Read-only Explanations work including 503 and generating states; the two write flows create backups and never touch other files.
- Tests, type checks and accessibility checks pass; `python tasks.py test` still reports 117 passed (plus the new backend tests).
- No file in the frozen list (section 1) has changed (verify with `git diff --stat`).
