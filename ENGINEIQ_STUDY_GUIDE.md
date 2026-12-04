# EngineIQ Study Guide — Complete Guide to Every UI Section & Feature

> **Live Web App:** `https://engineiq-web-production.up.railway.app/app/`  
> **Research Question:** *"Does the model that predicts Remaining Useful Life (RUL) most accurately also provide the most trustworthy uncertainty estimates and the most useful, retrieval-compatible explanations, or do these three qualities favor different models?"*

---

## 1. Big Picture: What EngineIQ Is & How It Works

**EngineIQ** is a controlled, auditable benchmark and explanation workbench built on the **NASA C-MAPSS** simulated turbofan engine degradation dataset (**FD001** and **FD003**). Rather than proposing a new state-of-the-art neural architecture, EngineIQ systematically compares four diverse model families across **three evaluation axes**:

1. **Axis 1 — Predictive Performance:** RMSE (raw vs. capped at 125 cycles) and NASA PHM08 asymmetric score across 100 official test engines and held-out validation engines.
2. **Axis 2 — Uncertainty & Attribution:** 90% prediction interval calibration (raw MC Dropout / LightGBM quantile regression vs. split-conformal widening), prediction interval width (MPIW), global permutation feature importance, and local occlusion sensitivity.
3. **Axis 3 — Retrieval-Grounded Explanations (RAG) & Validator:** Hybrid retrieval (BM25 + dense embeddings fused with Reciprocal Rank Fusion, plus cloud BM25 fallback) feeding structured JSON explanations checked by automated rules **R1–R7**, audited by human spot-checks and blinded relevance ratings.

### End-to-End 10-Stage Research Pipeline

1. **Dataset Verification & Splitting (`phase1`–`phase3`):** Sliding windows of length **30 cycles**, RUL labels capped at **125 cycles** during training, and engine-grouped 80/20 train/validation splits (`val_fraction = 0.2`) so no engine leaks across train and validation.
2. **Multi-Seed Training (`phase4`):** 4 models (**LSTM**, **GRU**, **1D-CNN+LSTM**, **LightGBM**) × 2 datasets (`FD001`, `FD003`) × 5 seeds (`42–46`) = **40 runs**, with prediction-SD collapse detection (`threshold = 1.0`).
3. **Accuracy & Paired Bootstrap (`phase5`):** 2,000-resample paired engine bootstrap confidence intervals across seeds.
4. **Uncertainty & Split-Conformal Calibration (`phase6`):** 50-pass MC Dropout (neural models) and `boost_from_average=False` pinball quantile heads (`0.05`, `0.50`, `0.95` for LightGBM), widened by split-conformal offset `q` fit strictly on validation engines.
5. **Attribution (`phase7`):** Permutation importance (`10` repeats on validation engines) + local single-feature window occlusion + Kendall $\tau$ / Top-5 stability across seeds and models.
6. **Knowledge Base (`phase8`):** 13 technical/authored documents chunked into **162 chunks** (`135` shareable in `chunks.jsonl` + `27` local-only in `chunks_local.jsonl`).
7. **Hybrid Retrieval (`phase9`):** BM25 + `BAAI/bge-small-en-v1.5` dense search fused via RRF ($k = 60$, top-5 chunks).
8. **Grounded Generation & R1–R7 Validator (`phase10`):** Deterministic query builder + strict JSON prompt (`explain_v4`) + two-attempt regeneration validator.
9. **Axis 3 Evaluation & Relevance Study (`phase11`):** Automatic `sensor_hit@5` and cross-model evidence overlap over all 100 test engines (seed 42), plus 40 blinded `(query, chunk)` relevance ratings.
10. **Three-Axis Synthesis & Web Workbench (`phase12` + FastAPI v0.4.0 + React 18 SPA):** Interactive dashboard enforcing anti-hype guardrails, data lineage captions, and export controls.

---

## 2. Global Navigation Shell & Study Guardrails (`Shell.tsx` & `Notices.tsx`)

Before diving into the 13 pages, understand the persistent controls wrapped around the entire interface:

### Top Header Controls
- **Sidebar Toggle (`≡`):** Collapses or expands the 13-page navigation sidebar.
- **Global Dataset Quick Switch (`FD001` | `FD003`):** Syncs `?dataset=` across URLs.
  - **FD001:** 1 operating condition, **1 fault mode** (High-Pressure Compressor [HPC] degradation). 11 of 100 official test engines exceed the 125-cycle RUL cap (up to 145 cycles).
  - **FD003:** 1 operating condition, **2 fault modes** (HPC degradation or fan degradation — without per-engine fault labels). 15 of 100 official test engines exceed the 125-cycle cap.
- **Quick Jump (`Ctrl+K` / `Cmd+K`):** Instant searchable modal to jump to any of the 13 routes.
- **Glossary Drawer (`Glossary`):** Explains core terms (`RUL`, `RMSE`, `NASA Score`, `MC Dropout`, `Conformal Widening`, `PICP`, `MPIW`, `Occlusion`, `Permutation Importance`, `RRF`, `Validator R1–R7`) with exact project numbers.
- **Print (`Print`):** Opens the A4-formatted `/app/summary` print view.
- **Theme Toggle (Light / Dark):** Colorblind-safe Okabe-Ito palette encoding **models** consistently (`LSTM`, `GRU`, `CNN-LSTM`, `LightGBM`), never winner/loser quality.
- **API Status Pill (`API v0.4.0`):** Polls `/v1/health` every 15 seconds; shows a red offline recovery banner with `python tasks.py serve` if unreachable.

### Mandatory Persistent Notices (Shown on Relevant Routes & Footer)
- **Notice A (Simulated Prototype):** *"Research prototype on simulated C-MAPSS data. Not for maintenance or safety decisions."*
- **Notice B (Relevance Labels):** *"Relevance labels were assigned by an LLM (single annotator) and are not human-reviewed."* (Global footer + Overview, Relevance, Printable Summary, Presenter Mode.)
- **Notice C (Validator Scope):** *"The validator checks that cited sources exist and were retrieved and that numbers match. It does not verify that the reasoning is correct."* (Explanations, Spot-check, Presenter Mode.)

### Source Maps & Honesty Rules Built Into Every Page
- Every chart/table displays a **SourceCaption** (`title`, exact repository `source_file` path, and one explicit methodological **caveat**).
- Accuracy tables **never** show medals, green/red winner coloring, or rank badges.
- Any predicted RUL value is **always** shown paired with its calibrated `[rul_lo, rul_hi]` interval (`rul_lo <= rul_pred <= rul_hi`).
- `train_seconds` (which included laptop sleep) and `results/phase10/summary.json` `pass_rate` (which mixes early debug-era prompt runs) are intentionally excluded.

---

## 3. Section-by-Section Walkthrough of Every UI Page (13 Routes)

### Page 1: Overview (`/app/` — `Overview.tsx`)
**Purpose:** Gives reviewers and instructors the honest top-level answer to the research question in 30 seconds.

- **Research Question Conclusion Card:** Displays the server-computed headline (`GET /v1/results/overview`) from Phase 12 `three_axis.csv` and `axis1_verdicts.csv`: accuracy cannot distinguish the four models, while uncertainty coverage/width and retrieved evidence differ across model families.
- **5 Clickable KPI Cards:**
  - **Training Runs:** `40` (`0 failed`) → links to `/training`.
  - **Datasets:** `2` (`FD001, FD003`) → links to `/accuracy`.
  - **Models:** `4` (`5 seeds each`) → links to `/accuracy`.
  - **KB Chunks:** `162` (`13 docs, 27 local-only`) → links to `/retrieval`.
  - **Saved Explanations:** `17` (`Validated R1–R7 cache`) → links to `/explanations`.
- **Three-Axis Comparison Matrices (`FD001` and `FD003`):** Side-by-side comparison in fixed model order showing:
  - **Axis 1:** Official Test RMSE `[95% CI]` + untested NASA Score.
  - **Axis 2:** 90% Test PICP (after conformal calibration) + Mean Width (MPIW in cycles).
  - **Axis 3:** `sensor_hit@5` (top-5 retrieval) + cross-model evidence overlap + LLM-assigned Mean Relevance (`0–2`, `n = 5` per dataset / `n = 10` combined).
- **Interactive Architecture Flow (`PipelineDiagram.tsx`):** Visualizes the 10-step EngineIQ pipeline from raw C-MAPSS windows to validated grounded explanations.
- **"What This Study Can and Cannot Claim" Card:** Summarizes `LIMITATIONS.md` directly so boundaries are front and center.
- **Collapsible Full Results Summary (`RESULTS.md`):** Toggleable raw markdown readout served from `/v1/results/report`.

---

### Page 2: Accuracy (Axis 1) (`/app/accuracy` — `Accuracy.tsx`)
**Purpose:** Examines whether any model predicts RUL more accurately, and *why* test errors exceed validation errors.

- **Interactive Controls:**
  - **Dataset (`FD001` / `FD003`)**
  - **Label basis (`Official raw RUL` vs. `Capped at 125`):** Crucial toggle showing the effect of the 125-cycle training ceiling on test engines whose true RUL goes up to 145 cycles.
  - **Detail model (`LSTM`, `GRU`, `CNN-LSTM`, `LightGBM`), Seed (`42–46`), Split (`test` / `val`), Validation Unit:** Updates the scatter, residual, histogram, and trajectory plots live.
- **Charts & Tables:**
  - **Forest Plot (`Test RMSE with 95% Bootstrap CIs`):** Shows overlapping horizontal error bars for all four models:
    - On **FD001 (raw):** LightGBM `14.18` `[11.72–16.60]`, LSTM `14.82` `[12.59–16.91]`, GRU `14.83` `[12.45–17.02]`, CNN-LSTM `14.90` `[12.54–17.12]`.
    - On **FD003 (raw):** CNN-LSTM `14.14` `[11.99–16.37]`, LightGBM `14.16` `[11.91–16.56]`, GRU `14.20` `[11.87–16.49]`, LSTM `14.58` `[12.45–16.68]`.
  - **Test Performance Table:** Seed mean ± SD, 95% engine bootstrap CI, capped RMSE, and asymmetric NASA score (explicitly marked untested). Notice LightGBM has SD = `0.00` because its training is deterministic across seeds `42–46`.
  - **Paired Bootstrap RMSE Differences Table:** Proves the null result: **0 of 6 pairs** on `FD001` test and **0 of 6 pairs** on `FD003` test (`0 of 24` test comparisons overall) are statistically distinguishable. Three small differences observed on validation (`1/6` FD001, `2/6` FD003) failed to generalize to the official test set.
  - **Diagnostic Trio (`Predicted vs True Scatter`, `Error vs True RUL`, `Residual Distribution`):** Reveals systematic over-prediction in mid-life engines (true RUL `30–100`) and systematic under-prediction above the `125` ceiling.
  - **Validation Trajectory + Worst Official Test Engines Table:** Inspects per-cycle trajectories and highlights which specific engine units drive the largest test errors.

---

### Page 3: Uncertainty (Axis 2) (`/app/uncertainty` — `Uncertainty.tsx`)
**Purpose:** Tests whether prediction intervals actually capture true RUL 90% of the time—and demonstrates why raw neural MC Dropout fails without conformal calibration.

- **Interactive Controls:**
  - **Dataset (`FD001` / `FD003`)**, **Split (`test_raw`, `test_capped`, `val_heldout`)**, **Nominal Level (`80%`, `90%`, `95%`)**, and **Trajectory Fan Model + Validation Engine Unit**.
- **Charts & Diagnostics:**
  - **Calibration Curve (`Empirical vs. Nominal Coverage`):** Compares empirical coverage against the ideal diagonal across levels `0.80`, `0.90`, `0.95`.
  - **Width vs. Critical-Bucket Width Grouped Bars:** Compares Mean Prediction Interval Width (MPIW) overall vs. specifically for critical end-of-life engines (`RUL < 30`). Note that LightGBM produces the narrowest intervals (`37.0` cycles on FD001; `34.2` cycles on FD003) at the expense of lower raw test coverage (`0.803` and `0.765`).
  - **Conformal Calibration Table:** Compares **before widening** vs. **after split-conformal widening**:
    - Neural MC Dropout before widening is badly overconfident on official test (`~49%–60%` coverage at nominal `90%`).
    - Split-conformal widening lifts held-out validation coverage to `88.2%–90.3%` and capped test coverage to `87.8%–89.6%`.
  - **Raw Coverage by True-RUL Bucket (`0–30`, `30–100`, `100–125`) & Above-Cap Breakdown (`results/paper/test_coverage_above_cap.csv`):** Proves the raw test coverage gap is largely an artifact of test engines above true RUL `125` (`11/100` FD001, `15/100` FD003) rather than poor calibration on degraded engines.
  - **80% / 90% / 95% Interval Fan Trajectory Chart:** Visualizes nested uncertainty bands evolving cycle-by-cycle for any selected validation engine.
  - **LightGBM Quantile Regression Diagnostic Card:** Documents why naive pinball GBDT upper quantiles collapsed due to ~30% of training labels sitting flat at `125`, and how `boost_from_average=False` resolved it.

---

### Page 4: Attribution (`/app/attribution` — `Attribution.tsx`)
**Purpose:** Inspects *which* turbofan sensors each model relies on, how stable those rankings are across random seeds and architectures, and how local occlusion works.

- **Interactive Controls:**
  - **Dataset (`FD001` / `FD003`)**, **Model (`LSTM`, `GRU`, `CNN-LSTM`, `LightGBM`)**, **Seed (`All seeds mean` or `42–46`)**, and **Local Occlusion Example Picker** (`lowest_rul`, `mid_life`, `highest_rul`).
- **Key Features & Sections:**
  - **Global Permutation Importance Bar Chart (Top 12 Sensors):** Measures validation RMSE increase when shuffling each feature (`10` repeats). Highlights HPC/core pressure & temperature signals such as `s11` (HPC outlet static pressure `Ps30`), `s4` (LPT outlet temperature `T50`), and `s9` (`Nc`).
  - **Cross-Model Sensor Heatmap (Top 15 Sensors × 4 Models):** Shows whether CNN-LSTM, GRU, LSTM, and LightGBM agree on important signals.
  - **Stability Table (Kendall $\tau$ & Top-5 Overlap):** Quantifies agreement across seeds within a model (`across_seeds`) and across architectures (`across_models`).
  - **Unreviewed Component Roll-up Chart (with Explicit Warning Banner):** Groups sensor importances into engine stations (`HPC`, `Fan`, `Core`, `LPT`, etc.), carrying an explicit caution that **5 low-confidence mappings (`s6`, `s10`, `s12`, `s15`, `s17`) have not been domain-expert reviewed**.
  - **Local Occlusion Diverging Bar Chart:** Shows per-engine feature perturbation $\Delta = \text{RUL}_{\text{occluded}} - \text{RUL}_{\text{original}}$ (negative delta means hiding the sensor dropped predicted RUL, so that sensor had been pushing RUL *up*). Explicitly reminds users that occlusion shows *model reliance*, not physical fault causality.
  - **Sensor Reference & Fleet Trends Table (`results/phase8/sensor_trends.csv`):** Lists all 21 C-MAPSS sensors, physical symbols, descriptions, and degradation slopes.

---

### Page 5: Retrieval & Knowledge Base (`/app/retrieval` — `Retrieval.tsx`)
**Purpose:** Audits the external knowledge corpus and benchmarks retrieval strategies before any LLM touches the text.

- **KB Overview & Source License Table:** Displays counts (**13 documents**, **162 chunks total**: **135 shareable** + **27 local-only** from PHM08 & C-MAPSS README whose licenses restrict redistribution). Shows lock badges on local-only documents.
- **Virtualized Searchable KB Chunk Browser:**
  - Instant keyword search (`s11`, `Ps30`, `fan`, etc.) plus filters by **Document (`doc_id`)**, **Component tag**, and **Fault mode tag**.
  - Clicking any chunk opens **`ChunkDrawer.tsx`** with full passage text, page/section metadata, sensor/component tags, license, and source URL.
  - **"Export Shareable Chunks CSV"** button automatically strips the `27` `local_only` chunks via `toShareableCsv()` so restricted text is never exported.
- **Retrieval Benchmark (`BM25` vs. `Dense` vs. `RRF`):** Bar chart + table comparing `Recall@5`, `MRR`, and `nDCG@5` on the 20-query draft gold set (`Recall@5 = 0.671` for RRF and BM25 — statistically indistinguishable on small $n = 20$).
- **Paired Retrieval Bootstrap Table & Saved Retrieval Example Inspector:** Lets users step through real queries showing exact dense ranks, BM25 ranks, and fused RRF scores.

---

### Page 6: Explanations (`/app/explanations` — `Explanations.tsx`)
**Purpose:** Connects live predictions + conformal intervals + RAG retrieval + structured R1–R7 validation in one interactive console.

- **Persistent Notices Displayed:** **Notice A** (Simulated Prototype) and **Notice C** (Validator scope).
- **Interactive Controls:**
  - **Dataset (`FD001` / `FD003`)**, **Model (`LSTM`, `GRU`, `CNN-LSTM`, `LightGBM`)**, **Test Engine Unit** (saved-cache units labeled `(saved cache)`), **`Explain (Cache-first)`**, and **`Generate Fresh (No Cache)`** (with live elapsed timer + Cancel button).
- **Live Prediction Card (`POST /v1/predict`):**
  - Displays point RUL prediction + mandatory 90% interval badge + Health State pill (`Healthy > 100`, `Warning 30–100`, `Critical < 30`) + official test ground truth label + Top-3 occlusion sensors (when available via live local weights or Phase 7/10 precomputed records) + calibration notes.
- **Grounded Explanation Card (`POST /v1/explain`):**
  - Shows explanation status (`ok`, `insufficient_evidence`, or `unavailable`), LLM provider/model/prompt version (`explain_v4@eeccb2bc63ac`), cache status, validator attempts, and latency.
  - Lists **Summary**, **Findings** with clickable inline **`CitationChip`** buttons (highlighting the source chunk and opening `ChunkDrawer`), and **Caveats**.
- **Validator Checklist (`R1–R7`):**
  - `R1`: Valid structured JSON matches output schema.
  - `R2`: Every cited chunk ID exists in the KB index.
  - `R3`: Every cited chunk ID was retrieved for *this* request.
  - `R4`: Every finding has at least one citation (unless `insufficient_evidence = true`).
  - `R5`: Numeric RUL/interval/sensor values match prediction facts or retrieved text; summary names the exact payload health state cleanly; summary sensor IDs belong to `top_sensors`.
  - `R6`: No fabricated manual/regulator codes (`AMM`, `ATA`, `FAA`, `EASA`, `AD`, `SB`) unless present verbatim in evidence.
  - `R7`: Mandatory simulated-data disclaimer appended programmatically (`generate.py`).
- **Retrieved Supporting Evidence Panel & Saved Explanations Gallery (`17` cached files):** Filterable by status (`ok`, `insufficient_evidence`, `unavailable`) and prompt version, linking directly to any saved engine.

---

### Page 7: Spot-check (`/app/explanations/spot-check` — `SpotCheck.tsx`)
**Purpose:** Dedicated human-in-the-loop audit tool to overcome Notice C (*passing R1–R7 does not prove reasoning quality*).

- **Keyboard-Driven Triage:** `←` / `→` (or `J` / `K`) navigates saved explanations; `Y` / `N` marks `reasoning_acceptable` as `yes` or `no`; notes textarea records reviewer comments.
- **Side-by-Side Layout:** Shows the explanation claims and clickable citations on the left, and full retrieved KB evidence excerpts on the right.
- **Safe Persistence (`PUT /v1/spot-check`):** Creates a timestamped `results/phase10/spot_check_before_edit.csv` backup before first modification and updates only the target row.

---

### Page 8: Relevance (Axis 3) (`/app/relevance` — `Relevance.tsx`)
**Purpose:** Evaluates Axis 3 (*Are retrieved passages actually useful for explaining a model's prediction?*) while enforcing Notice B.

- **Persistent Notice:** **Notice B** banner + `n_human_reviewed of 40` badge + **`Re-run relevance evaluation`** button (`POST /v1/relevance/rerun`).
- **Relevance Summary Chart & Bootstrap Table:** Shows per-model `mean_label` (`0–2` scale), `share_useful` (`label >= 1`: 90%–100%), and `share_sufficient` (`label == 2`: 10%–50%) with 95% CIs (`n = 10` pairs per model combined, `5` per dataset). Shows that retrieval is almost always topically related, rarely self-sufficient on its own, and shows no clear model winner.
- **Automatic Retrieval Metrics (`results/phase11/axis3_summary.csv`):** Displays `sensor_hit@5` (`93.8%–96.8%` across models) and mean evidence overlap (`LightGBM` overlaps least with neural models at `0.638` on FD001 and `0.650` on FD003) across all 100 test engines. Note: the circular tag proxy (`axis3_overlap`) is explicitly caveated.
- **40 Query-Chunk Pairs Editor (`PUT /v1/relevance-labels`):** Lets human reviewers audit each blinded `(query, chunk)` pair, switch its `0/1/2` label, add notes, inspect the chunk text in `ChunkDrawer`, and mark `human_reviewed` (`relevance_labels_before_edit.csv` backup protected).

---

### Page 9: Training & Reproducibility (`/app/training` — `Training.tsx`)
**Purpose:** Proves training integrity, zero collapsed runs, and configuration transparency.

- **Interactive Epoch Learning Curve Viewer:** Select Dataset, Model, and Seed to inspect Train MSE, Val MSE, Val RMSE (cycles), and Val Prediction SD trajectories (plus tabular fallback). Selecting `LightGBM` displays a clear explanatory note that tree-based pinball/MSE boosting stops on early-stopping iterations rather than neural epochs.
- **All 40 Saved Run Metadata Records Table:** Lists run ID, feature count (`18`), parameter count (e.g., `43,201` for FD001 GRU), best epoch / iteration, best validation RMSE, prediction SD (minimum `38.0` cycles across all 40 runs, well above the collapse threshold `1.0`), `collapsed = false`, config hashes, and library versions. *Explicitly omits `train_seconds`.*
- **Reproduction Commands & Effective Read-Only Config (`configs/base.yaml` sanitized):** Allows auditors to inspect every hyperparameter without leaking secrets.

---

### Page 10: Export & Data (`/app/export` — `Export.tsx`)
**Purpose:** One-click sharing of figures and CSV tables without accidentally leaking license-restricted KB content.

- **One-Click Shareable Bundle (`.zip` via `JSZip`):** Packages `three_axis.csv`, `accuracy_table.csv`, `pairwise_tests.csv`, `uncertainty_table.csv`, `attribution_stability.csv`, `retrieval_metrics.csv`, `relevance_summary.csv`, `shareable_kb_chunks.csv` (automatically excluding the `27` `local_only` chunks), `RESULTS.md`, and a transparent `MANIFEST.txt`.
- **Individual CSV Downloads & Whitelisted PNG Figures:** Lists and previews all 10 server-served matplotlib PNGs (`/v1/figures/{figure_id}`).

---

### Page 11: Printable Summary (`/app/summary` — `PrintableSummary.tsx`)
**Purpose:** Clean, distraction-free A4 executive handout for printing or saving as PDF (`window.print()`). Combines Notice A, Notice B, the Three-Axis FD001/FD003 table, 3 compact ECharts snapshots (RMSE forest, Calibration curve, Mean relevance), and `LIMITATIONS.md` boundaries.

---

### Page 12: Verification (`/app/verification` — `Verification.tsx`)
**Purpose:** Live integrity check verifying that every artifact backing the UI exists on disk (`GET /v1/verify`).

- Displays KPI summary (**Required UI Files `n_ok / n_total`**, **KB Chunks `162 = 135 shared + 27 local-only`**, **Saved Explanations `17`**, **Neural Training Logs `30`**), API v0.4.0 contract status (`docs/openapi_v0.4.0.json`), and a scrollable per-file byte-size checklist.

---

### Page 13: Presenter Mode (`/app/present` — `Presenter.tsx`)
**Purpose:** Full-screen 10-slide live demo deck for classroom/thesis/conference presentations. Includes an interactive speaker timer (`MM:SS` play/pause/reset), keyboard slide navigation (`←`/`→`/`Space`), dot pagination, live ECharts embeds (Accuracy Forest Plot, Conformal Calibration, GRU Component Roll-up, Relevance Mean), and persistent Notices A/B/C.

---

## 4. Cloud Deployment Architecture & Online RAG Modes

### How EngineIQ Runs on Railway (`Dockerfile` + `app.py` + `results_store.py`)
- **Multi-Stage Image:** `node:20-alpine` compiles `frontend/dist/`, then `python:3.13-slim` installs the lightweight FastAPI/NumPy/Pandas/SciPy/YAML/Pydantic/`rank_bm25`/`httpx` runtime (`-e .`, `ENGINEIQ_ROOT=/app`). Heavy local artifacts (`models_store/` 41 MB, `data/raw/` 43 MB, `chunks_local.jsonl`, `data/knowledge_base/raw/`) stay excluded from GitHub and Docker.
- **Cloud Artifact Fallbacks:**
  - `/v1/engines` & `/v1/predict`: Uses committed Phase 5 predictions (`results/phase5/predictions/`), Phase 6 conformal intervals (`results/phase6/predictions/`), and precomputed Phase 7/Phase 10 occlusion (`local_examples.csv` + saved explanation caches) when `models_store/` and `data/raw/` are absent.
  - `/v1/results/runs` & LightGBM curves: Uses committed [runs_metadata_snapshot.json](src/engineiq/service/runs_metadata_snapshot.json) preserving exact metadata for all 40 runs.
- **Online RAG Pipeline (`/v1/explain`):**
  - **Retrieval Fallback:** When `sentence-transformers` and `data/knowledge_base/index/` are absent in the container, `_rag_parts()` automatically falls back to **BM25 lexical search (`mode="bm25"`)** over the 135 public/authored chunks in `data/knowledge_base/processed/chunks.jsonl`.
  - **LLM Provider Resolution (`_effective_llm_cfg()`):** Supports cloud API keys via Railway environment variables (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, or custom `ENGINEIQ_LLM_PROVIDER` + `ENGINEIQ_LLM_BASE_URL` + `ENGINEIQ_LLM_MODEL` + `ENGINEIQ_LLM_KEY`) cleanly overriding local `http://127.0.0.1:11434` Ollama defaults.
