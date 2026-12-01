# EngineIQ — CONTEXT.md

> **Version:** v8 (generation 8) | **Last updated:** 2026-12-01 (IST) | **Owner:** Soahum / Milind | **Target:** Capstone Viva (05.12.2026) & Paper
>
> **Purpose:** the single, self-contained source of truth for the EngineIQ project: its current verified state (v8, Windows CPU + full UI), its full history from the first idea (v7 below), every decision and why it was made, everything built and measured, and what remains for the human owner.

---

## v8 UPDATE (2026-12-01 — Current State After Phase 10, UI, & Verification)

> **Supersedes v7 `START HERE` where they differ:** Phase 10 has now been run on Windows (`qwen2.5:7b` via Ollama on CPU), Axis 3 relevance scoring has been populated (with Claude-assigned labels pending human review), and the full 11-route Streamlit results-and-explanation UI has been built and verified.

### Current one-paragraph summary
**EngineIQ** (B.Tech IT, AI/ML, MSIT New Delhi; viva 05.12.2026) evaluates explainable RUL prediction on simulated NASA C-MAPSS **FD001** and **FD003** across four models (**LSTM, GRU, CNN-LSTM, LightGBM**), calibrated 90% intervals (MC Dropout / LightGBM quantile heads + split-conformal widening), sensor attribution (permutation importance + occlusion), and RAG-grounded LLM explanations (`qwen2.5:7b` via Ollama, checked by validator **R1–R7**). **Honest headline:** accuracy cannot separate the models (**0 of 24** paired official test comparisons distinguishable); the contribution is the three-axis evaluation discipline and auditable pipeline.

### Current status of every component (verified 2026-12-01)

| Area | Status | Verified evidence / notes |
|---|---|---|
| Phases 1–9 (Data, Training, Accuracy, Uncertainty, Attribution, KB, Retrieval) | **DONE & FROZEN** | `results/phase1`–`phase9`, `results/paper/`, `models_store/` (40 runs + 1 smoke). Never retrain or alter `results/`. |
| Phase 10 (LLM explanations, `qwen2.5:7b` CPU) | **DONE for GRU seed 42** | Prompt `explain_v4@eeccb2bc63ac`: **10 of 10** unseen test engines passed R1–R7 (9 first-try, FD001 unit 50 on retry); **6 of 7** on tuned-on set (`FD003_gru_42_54.json` is restored `v3` pass). **17** saved JSONs in `results/phase10/explanations/`. Never quote `summary.json` `pass_rate` (`0.6296`) as v4 performance. |
| Phase 11 (Axis 3 & relevance) | **AUTOMATIC DONE; LABELS LLM-ASSIGNED** | `data/knowledge_base/relevance_labels.csv` has 40/40 labels assigned by Claude (single annotator, **not human-reviewed**); `results/phase11/relevance_summary.csv` generated. |
| Phase 12 (Three-axis summary) | **DONE** | `results/phase12/three_axis.csv`, `axis1_verdicts.csv`, `RESULTS.md` (cp1252 `±` character; read with UTF-8 -> cp1252 fallback). |
| FastAPI service (`src/engineiq/service/app.py`) | **DONE & EXTENDED** | Existing `/v1/health`, `/v1/engines`, `/v1/predict`, `/v1/explain` preserved; added optional `attempts`, `latency_s`, `retrieved`, `queries` plus `GET /v1/explanations`, `GET /v1/explanations/{dataset}/{model}/{seed}/{unit_id}`, `GET /v1/chunks`, `GET /v1/chunks/{chunk_id}`. |
| Streamlit UI (`src/engineiq/dashboard/`) | **DONE & VERIFIED** | 11 routes (`Overview`, `Accuracy (Axis 1)`, `Uncertainty (Axis 2)`, `Attribution`, `Retrieval & KB`, `Explanations`, `Relevance study (Axis 3)`, `Training & reproducibility`, `Export & print`, `Printable summary`, `Verification`), `.streamlit/config.toml`, `data_access.py`, `charts.py`, `components.py`, `ui_check.py`. |
| Windows UTF-8 fixes (`src/engineiq/rag/`) | **DONE** | Added `encoding="utf-8"` to `read_text`/`write_text`/`open` in `axis3.py`, `eval_retrieval.py`, `example_retrievals.py`, `generate.py`, `index.py`, `llm.py`, `phase10_summary.py`. |
| Tests & checks | **PASSING** | `python tasks.py test`: **117 passed** (95 original + 22 new UI/endpoint tests); `python tasks.py ui-check`: all 44 files + 162 KB chunks + 17 explanations + 30 training logs `OK`; `mypy src/engineiq/dashboard src/engineiq/service --ignore-missing-imports`: **0 errors**. |

### Exact Windows `cmd` commands (run in every new terminal)
```bat
cd C:\Users\SOAHUM\OneDrive\Desktop\engineiq
.venv\Scripts\activate.bat
set PYTHONUTF8=1
```
- **Terminal 1 (optional, for live LLM explanations; 30–120s per CPU call):** `ollama serve`
- **Terminal 2 (FastAPI backend, port 8000):** `python tasks.py serve`
- **Terminal 3 (Streamlit UI, port 8501):** `python tasks.py dashboard` (or `python tasks.py ui`)
- **Checks:** `python tasks.py ui-check` · `python tasks.py test` · `python tasks.py results`

### What only the human can do (never fake)
1. **Human spot-check (`results/phase10/spot_check.csv`):** Currently `0 of 17` rated (`reasoning_acceptable`, `notes`). Review side-by-side with cited chunks in **Explanations -> Human spot-check** and save.
2. **Human relevance review (`data/knowledge_base/relevance_labels.csv`):** Review the 40 Claude-assigned `0/1/2` labels in **Relevance study (Axis 3)**, save (auto-creates `relevance_labels_before_edit.csv` backup on first write), and click **Re-run relevance evaluation**.
3. **Final report / paper / viva wording** for 05.12.2026.

### Non-negotiable rules & caveats for any future assistant
- Never retrain models or modify `results/` (except human saves to `spot_check.csv`), `results_baseline_v1/`, `configs/`, `prompts/`, `data/` (except `relevance_labels.csv`), or `src/engineiq/rag/validate.py`.
- Never name an accuracy winner (`0 of 24` test pairs distinguishable).
- Always keep the three mandatory notices visible (simulated prototype banner; Claude single-annotator relevance notice; validator does not verify reasoning).
- Never quote `results/phase10/summary.json`'s `pass_rate` (`0.6296`) as v4 performance, and never quote `train_seconds` as CPU speed (historical logs included laptop sleep).

---

*(Historical v7 snapshot from 2026-11-10 follows below for reference.)*

## Contents

- **START HERE** (cold-start guide: state, overnight results, first reply, the Windows Phase 10 procedure, ready-to-paste commands, human tasks, rules, traps)
- 0. How to use this file (instructions for the receiving LLM)
- 1. Status snapshot
- **H. Project history, from the first idea to today (all generations)**
- 2. Mission, hard rules, locked decisions, limitations
- 3. Decision register
- 4. Environment, hardware, tooling, GitHub
- 5. Dataset facts and sensor reference
- 6. Code layout, configs, service, dashboard, how to run
- 7. Completed work and results (Phases 1-7b)
- **7B. Completed work and results (Phases 8-16)**
- 8. RAG pipeline: design for Phases 8-11 (built; differences in 8.10)
- 9. RAG compute, cost and hardware analysis
- 10. Roadmap: Phases 8-16, GitHub setup, housekeeping
- 11. Deviations from the original brief
- 12. Mistakes made (do not repeat)
- 13. How to work with this user
- 14. Questions the user already asked
- 15. Glossary
- 16. Generation log
- 17. Prompt pack (starter message, update prompt, research-paper prompt, comprehension check)
- 18. Deliverables inventory

**Small context window?** Paste only: START HERE, 0, 1, 2, 3, 6 (6.2-6.5), 7B and 10. Say so to the receiving LLM; it can ask for other sections when needed. For Phase 10 alone, START HERE + 6.3 + 7B.3 + 8.7 are enough.

---

## START HERE (cold-start guide)

### S.0 Read this first: where the project stands (v7, Tue 2026-11-10, afternoon)

**One sentence.** Everything that does not need a running language model or a human is built, tested and measured; the next step is **Phase 10 on the user's Windows laptop (it has a GPU)**, following S.3 below.

**What happened in the last 24 hours (all on the user's MacBook Air, `/Users/parthkrishangoswami/Desktop/engineiq`):**
- Morning/evening of 2026-11-10: the IEEE paper was finished (`docs/paper/`), the Mac environment was set up, Phase 8 (knowledge base) was built.
- Night of 2026-11-10 (user asleep, "do the rest yourself"): Phases 9, 11 and 12 were built and run; Phases 10, 14 and 15 were coded and tested without a real LLM; part of Phase 16 (tooling and docs) was written. Mac-only steps (PyTorch models, the embedding model) ran through a small job runner the user started (`tools/overnight_runner.sh`; jobs in `jobs/`).
- 02:37: the user moved Phase 10 to the Windows laptop (decision S20) and asked for this handoff file.
- Afternoon (this version, v7): the overnight results were recorded (S.0b), the type-checker findings in the new code were fixed, and every section of this file was refreshed.

| Phase | Status | Evidence |
|---|---|---|
| 0-7b | DONE (earlier generations) | section 7, `results/phase1`-`phase7` |
| 8 Knowledge base | DONE; human review of the authored documents and chunk tags PENDING | `reports/phase_8.md`; 13 documents, 162 chunks |
| 9 Retrieval | DONE; the 20-question gold set is an unverified draft | `reports/phase_9.md` |
| 10 Explanations (LLM) | CODE DONE and tested with fake/replay clients; **no LLM has run yet -> S.3, on Windows** | `reports/phase_10.md` |
| 11 RAG evaluation, Axis 3 | DONE except the 40 human relevance labels | `reports/phase_11.md` |
| 12 Three-axis comparison | DONE, provisional on Axis 3 | `reports/phase_12.md`, generated `RESULTS.md` |
| 13 NGAFID anomaly module | NOT STARTED (needs registration and a data download by the user) | |
| 14 Service `/v1/explain` | DONE (tests pass on the Mac) | `reports/phase_14_15.md` |
| 15 Dashboard explanation panel | CODE DONE; never looked at by a human | `reports/phase_14_15.md` |
| 16 Packaging and docs | PARTIAL: `tasks.py`, README, LIMITATIONS, MODEL_CARD, CI file, OpenAPI export, `requirements.lock` done; Docker, GitHub, 80% coverage, end-to-end reproduce run NOT done | section 10.1 |

**Overnight runner jobs** (`jobs/runner.log`; each job's output in `jobs/done/<job>.log`):

| Job | What | Result |
|---|---|---|
| 001 | Phase 9 evaluation (BM25 / dense / RRF), example retrievals, full test suite | PASS: 87 tests passed; retrieval table in 1.6 |
| 002 | Axis 3 occlusion for all 4 models in one process | CRASHED: segmentation fault when LightGBM ran after the PyTorch models (OpenMP clash) |
| 003 | Axis 3 again, one model per process, then retrieval | PASS: 4 x 200 engines; `relevance_labels.csv` created |
| 004 | Install Ollama on the Mac | Never queued: Claude's safety check blocks installing software; the user was asked to install it, then Phase 10 moved to Windows |
| 005 | Phase 10 on 7 engines with a small local model | Gave up after its 3-hour wait (no Ollama on the Mac); expected |
| 006 | Axis 3 retrieval rerun after the "lPT" wording fix | PASS: identical numbers |
| 007 | `/v1/explain` + service tests, then the full suite | PASS: 7 + 95 tests passed |
| 008 | OpenAPI export, `requirements.lock`, coverage, mypy, ruff | DONE: see S.0b |
| 009 | Full suite + mypy after the afternoon type fixes | NOT RUN: the runner had been stopped (last heartbeat 14:54 IST); see S.0b |

**The runner is stopped.** It is no longer needed. `jobs/` (git-ignored) and `tools/overnight_runner.sh` can be deleted whenever the user wants (both listed in `INSTALL_LOG.md`).

### S.0b Results of the overnight jobs 006-008 and the afternoon fixes

- **Job 006:** the Axis 3 retrieval rerun after fixing the sensor phrase "lPT coolant bleed" gave identical numbers (the retrievers lowercase text); `results/phase9/example_retrievals.jsonl` rewritten in RRF mode. `RESULTS.md` unchanged.
- **Job 007:** `tests/unit/test_service_explain.py` + `tests/unit/test_service.py`: 7 passed; full suite: **95 passed** (Mac, 05:34 IST).
- **Job 008 (Mac, Python 3.13.18):**
  - `docs/openapi_v0.3.0.json` written (paths `/v1/health`, `/v1/engines`, `/v1/predict`, `/v1/explain`).
  - `requirements.lock` written: 101 packages (`pip freeze --exclude-editable`). Key versions: torch 2.15.0, lightgbm 4.7.0, numpy 2.5.4, pandas 3.1.1, scikit-learn 1.9.1, pydantic 2.14.3, fastapi 0.162.2, streamlit 1.67.0, pymupdf 2.1, rank-bm25 0.2.2, faiss-cpu 1.15.1, sentence-transformers 6.2.0, transformers 5.22.2.
  - Coverage of `src/`: **54%** (target 80%). Untested: training scripts (`run_all`, `run_experiment`, `run_gbm`, `trainer`: 0%), plotting and paper scripts (0%), `run_uncertainty` 18%, `run_attribution` 40%; the RAG package is mostly 59-100% (`axis3` 46%, `eval_retrieval` 38%, `example_retrievals` 38%: their CLI parts need the models).
  - mypy on `src/engineiq`: 46 errors in 19 files (8 of them in the new RAG code). ruff on `src` and `tests`: 27 findings, all in older code (unused variables, `lru_cache(maxsize=None)`, blind `except`, string concatenation style).
- **Afternoon fixes (Claude's Linux workspace):** all type errors in the new code fixed (renamed a reused variable in `generate.py`, typed groupby keys, `Optional` guards, explicit `dict[str, Any]`); `mypy src/engineiq/rag src/engineiq/evaluation/three_axis.py` -> **no issues in 22 files**; ruff clean on the same files; the 70 tests of `test_rag_phase8/9/10/11` and `test_phase12` pass; the knowledge base rebuilds byte-identically (the saved index fingerprint still matches); `RESULTS.md` regenerates unchanged. The full Mac suite was NOT rerun after these type-only changes (job 009 never ran): **run `python tasks.py test` once on Windows (S.3 step 3) as the check.** Remaining mypy errors (about 38) are in older code (Phases 3-7) and do not block anything.

### S.1 The project in five lines

1. **EngineIQ** predicts the Remaining Useful Life (RUL) of simulated aircraft turbofan engines (NASA C-MAPSS FD001, FD003) with LSTM, GRU, CNN-LSTM and LightGBM, attaches calibrated 90% intervals, explains which sensors drove each prediction (occlusion), and writes evidence-grounded explanations with RAG (BM25 + dense retrieval fused by RRF; a validated LLM answer with citations).
2. **Research question:** does the most accurate model also give the most trustworthy uncertainty and the most useful retrieval-compatible explanations, or do the three qualities favor different models?
3. **Answer so far (`RESULTS.md`):** accuracy cannot separate the models (0 of 24 test pairs distinguishable); after conformal widening every model reaches about 0.90 validation coverage, LightGBM has the narrowest intervals but the lowest raw-test coverage; on Axis 3 all models retrieve sensor-relevant evidence, LightGBM's evidence differs most. No winner is named. Human relevance labels and LLM explanations are still missing.
4. **Next:** Phase 10 on Windows (S.3), then the human tasks (S.5), then Phase 16 leftovers (Docker, GitHub), Phase 13 if data arrives.
5. **The user** wants exact steps, one at a time, with output pasted back; ends of replies should list the exact next steps.

### S.2 Your first reply (template for the receiving LLM, Windows session)

```
Status (6-8 lines, own words): everything except Phase 10 (LLM explanations), Phase 13 and human reviews is done; Phase 10 code is written and tested with fake clients; this Windows laptop is where the LLM runs.
Next action: S.3 step 1 (bring the Mac copy of the project onto this laptop).
One question: is the Mac's project folder already copied here (where?), and what does  nvidia-smi  print?
```

Decision tree: output of an S.3 step -> continue with the next step. The user asks for the paper -> P3 (section 17) and `docs/paper/`. The user asks for an updated context file -> P2. The user's message contradicts this file -> the user wins.

### S.3 Phase 10 on Windows, in exact order (give ONE step at a time; PowerShell in VS Code, project root)

| # | Step | What correct looks like |
|---|---|---|
| 1 | **Copy the project from the Mac.** On the Mac: zip `~/Desktop/engineiq` WITHOUT `.venv`, `jobs/` and `__pycache__` (for example `cd ~/Desktop && zip -r engineiq_2026-11-10.zip engineiq -x "engineiq/.venv/*" "engineiq/jobs/*" "*/__pycache__/*" "*.DS_Store"`), move it to Windows (USB drive or the user's cloud drive). On Windows: rename the OLD folder `C:\Users\ms_20\Desktop\engineiq` to `engineiq_old_windows` (keep it until the new one works), then unzip so the project is at `C:\Users\ms_20\Desktop\engineiq`. The zip contains `models_store/`, `data/raw/`, `results/`, the knowledge base with its saved index and its local-only files (allowed: the user's own machines). If the OLD folder has `reports\phase_0.md` ... `phase_7b_*.md` (the Mac copy never had them), copy those files into the new `reports\` folder. | `dir C:\Users\ms_20\Desktop\engineiq` lists `CONTEXT.md`, `tasks.py`, `models_store`, `data`, `src` |
| 2 | **Fresh environment** (do not reuse the old `.venv`): `py -3.13 -m venv .venv`; `.venv\Scripts\Activate.ps1`; `pip install -e ".[dev]"` | ends with `Successfully installed ... engineiq-0.1.0` |
| 3 | **Tests:** `python tasks.py test` | all pass: **95 passed** on the Mac (job 007, 05:34 IST); this run also checks the afternoon type-only fixes (S.0b). On Windows, dense search uses FAISS (`rag.retrieval.dense_backend: auto`); if any run crashes or freezes with an OpenMP message, set `dense_backend: numpy` in `configs/base.yaml` (same ranking). If a test fails, paste the full output before doing anything else |
| 4 | **Retrieval works here:** `python -m engineiq.rag.example_retrievals` (downloads BAAI/bge-small-en-v1.5 once, about 130 MB; the saved index in `data/knowledge_base/index/` is reused because the chunk files are byte-identical) | `wrote 24 examples ... (mode rrf)`. If it says `dense index is stale`, rebuild it with `python -m engineiq.rag.index` (about a minute) and run step 4 again |
| 5 | **GPU check:** `nvidia-smi` | a table with the GPU name and memory (for example "8188MiB"). No NVIDIA GPU -> use the smallest model in step 7 |
| 6 | **Install Ollama for Windows** from ollama.com (normal installer; it runs in the background and uses the NVIDIA GPU automatically); then `ollama --version` | a version number |
| 7 | **Pull a model** by GPU memory (ESTIMATE, sizes of 4-bit models): 4 GB -> `qwen2.5:3b`; 6-8 GB -> `qwen2.5:7b` (default choice); 12 GB+ -> `qwen2.5:14b`. Command: `ollama pull qwen2.5:7b` | `success` |
| 8 | **Configure:** in `configs/base.yaml` under `rag: llm:` set `provider: ollama` and `model: qwen2.5:7b` (keep `temperature: 0.0`, `max_tokens: 400`). Verify with `Select-String -Path configs\base.yaml -Pattern "provider:|model: qwen"` | shows both lines |
| 9 | **One engine first:** `python -m engineiq.rag.generate --dataset FD001 --model gru --units 34` | `FD001 unit 34: ok (attempts 1) -> results\phase10\explanations\FD001_gru_42_34.json`. `unavailable` = read the errors in that JSON and in `results\phase10\failures.jsonl`; common fixes: if the error is R1 (not valid JSON, for example "Unterminated string": the answer was cut off), raise `max_tokens` to 700; if the model invents numbers or references (R5, R6), try a bigger model; only then tighten the prompt (a new file `prompts/explain_v2.txt` and `rag.llm.prompt_file`; never edit v1 silently) |
| 10 | **Limited set (user's wish: test on a few engines, not everything):** `python -m engineiq.rag.generate --dataset FD001 --model gru --units 25 34 43` and `python -m engineiq.rag.generate --dataset FD003 --model gru --units 25 37 82 54` (the Phase 7 example engines + demo engine 54) | 7 JSON files |
| 11 | **Summary + spot-check sheet:** `python -m engineiq.rag.phase10_summary` | prints the pass rate; writes `results\phase10\summary.csv`, `summary.json`, `spot_check.csv` |
| 12 | **Optional widening:** the same units for `--model lstm`, `cnn_lstm`, `lightgbm` (run each model as its own command) | 21 more files |
| 13 | **Human spot-check:** the user fills `reasoning_acceptable` (yes/no) and `notes` in `results\phase10\spot_check.csv` for the 7-15 explanations | filled sheet |
| 14 | **Write-up:** add the pass rate, provider, model, prompt version and spot-check result to `reports/phase_10.md`; rerun `python tasks.py results`; update this file (P2) | updated report and `RESULTS.md` |
| 15 | **Demo check:** two terminals: `python tasks.py serve` and `python tasks.py dashboard`; pick FD003 engine 54, GRU; the explanation panel should show "from cache" | the panel shows the summary, findings with chunk ids and a citations table |

Notes for step 9-12: the true RUL is never sent to the LLM; every explanation is checked by rules R1-R6 and gets the disclaimer from code (R7); a failed explanation is never shown. Use `--embedder none` only if the embedding model cannot load (falls back to BM25).

### S.4 Ready-to-paste: steps 2-4 in one go (Windows PowerShell, after step 1)

```powershell
cd C:\Users\ms_20\Desktop\engineiq
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python tasks.py test
python -m engineiq.rag.example_retrievals
nvidia-smi
```

### S.5 What only the user can do (BLOCKED_ON_HUMAN; also in `reports/BLOCKERS.md`)

1. Phase 10 spot-check of the generated explanations (S.3 step 13).
2. Relevance labels: fill `label_0_1_2` (0 irrelevant, 1 related background, 2 directly relevant and enough for a claim) in `data/knowledge_base/relevance_labels.csv` (40 rows), then `python -m engineiq.rag.eval_relevance` and `python tasks.py results`.
3. Review the 20 draft retrieval questions in `data/knowledge_base/gold_retrieval.jsonl` and fill `relevant_yes_no` in `results/phase9/gold_review_pool.csv`; then Claude adds the confirmed labels and reruns `python -m engineiq.rag.eval_retrieval`.
4. Review the authored knowledge-base documents (`data/knowledge_base/authored/*.md`: sensor reference, project note, six synthesized notes) and the chunk tags.
5. Review the sensor-to-component map (`configs/sensor_to_component.yaml`; s6, s10, s12, s15, s17 are low confidence).
6. GitHub (deferred by the user), NGAFID registration and download (Phase 13), presentation date.

### S.6 Ground rules in ten lines

1. Do not redo DONE work; do not reopen LOCKED or DECIDED items (sections 2.3, 3).
2. Never invent numbers, citations, document sections, prices or timings; ESTIMATE tags must survive.
3. One step at a time; ask for output; do not claim success without it.
4. At most ONE question per reply, only when it blocks the next step.
5. Every pipeline step in its own Python process (PyTorch, LightGBM and FAISS each load OpenMP; together they crashed on macOS). `tasks.py` already does this.
6. Secrets never enter the repo (`.env` is git-ignored; the LLM key, if any, goes there).
7. Nothing in RAG is trained; the prompt is versioned (`prompts/explain_v1.txt`, version id includes its hash); never edit a prompt silently, make v2.
8. Do not name an accuracy winner; no per-engine fault-mode claims for FD003; component-level claims rest on an unreviewed map.
9. `RESULTS.md` is generated (`python tasks.py results`); never hand-edit numbers.
10. Refresh this file at the end of every phase (prompt P2).

### S.7 Known traps (each cost real time)

- **OpenMP crashes:** FAISS + PyTorch (segfault in `eval_retrieval` on macOS) and PyTorch + LightGBM in one process (segfault in Axis 3). Fixes: numpy dense backend on macOS; one model per process. Watch for the same on Windows.
- **Two files named `app.py`** (`service/app.py` = FastAPI, `dashboard/app.py` = Streamlit).
- **Restart the service** after code changes; the bare URL returning `{"detail":"Not Found"}` is normal (use `/docs`).
- **Cached explanations are only served for the same prediction** (within 0.5 cycles). Explanations generated on Windows may not be served on another machine if its prediction differs (LightGBM FD003 differed by up to 1.4 cycles between Windows and macOS/Linux).
- **LightGBM's five seeds are identical** (deterministic training): its seed standard deviation of 0 is real, not a bug.
- **Local-only sources** (`phm08_damage_propagation`, `cmapss_readme`) and `processed/chunks_local.jsonl` must never be committed or published.
- **Never quote `train_seconds`** (includes laptop sleep). **LightGBM interval numbers from before the quantile fix are invalid.**
- **`all-MiniLM-L6-v2` would truncate** the 300-450-token chunks; the chosen bge-small model does not (0 of 162 truncated).
- **LightGBM in the Mac service is UNTESTED:** the service process loads PyTorch (through `run_attribution`), and PyTorch + LightGBM in one process crashed on macOS. `/v1/predict` with `model: lightgbm` worked on Windows in Phase 7b; on the Mac, use the neural models for demos unless it is checked first.
- **Windows path vs Mac path:** commands in this file use the Windows path `C:\Users\ms_20\Desktop\engineiq`; on the Mac the project is `/Users/parthkrishangoswami/Desktop/engineiq` (activate with `source .venv/bin/activate`).
- **The stale-index guard is deliberate:** `data/knowledge_base/index/meta.json` stores a hash of the chunk files; any change to the knowledge base (or line-ending conversion by git) makes retrieval refuse the old index. Fix: `python -m engineiq.rag.index`.

### S.8 Freshness check

This file is v7, Tue 2026-11-10 (afternoon, IST). If the user reports newer progress (for example Phase 10 already started on Windows), trust the user, continue from their position, and record the change with P2 (section 17) at the end of the session.

---

## 0. How to use this file (instructions for the receiving LLM)

1. **Ground truth for state.** Treat sections 1-7 as the true state of the project. Do not redo DONE work. Do not re-open LOCKED or DECIDED items. Do not invent project state that is not written here. Items tagged PROPOSED, OPEN or ESTIMATE (sections 3, 8, 9, 10) are NOT facts.
2. **Status words used throughout this file:**

| Tag | Meaning |
|---|---|
| DONE | Finished; verified by generated output unless noted otherwise |
| LOCKED | Fixed by the original brief; do not change without the user's explicit say-so |
| DECIDED | The user made this choice during the build |
| PROPOSED | Suggested by Claude, NOT agreed by the user. May be used as a stated default; say so openly |
| OPEN | Not decided yet; a default may be named |
| PENDING | Waiting on the user or on a later step |
| UNCONFIRMED | Claimed but not verified from output; ask the user to verify |
| BLOCKED_ON_HUMAN | Needs a human action that cannot be faked (download, labelling, review) |
| ESTIMATE | A number from general knowledge, not measured on this project; never quote as a result |

3. **First-reply protocol.** When this file is pasted at the start of a chat: (a) summarise the status in 6-8 lines in your own words; (b) name the next action from section 1.3; (c) ask at most ONE question, and only if it blocks the next step; (d) otherwise begin step 1 of the next action. Do not ask the user to re-explain anything that is in this file. Do not end every reply with "shall we start?"; when the user says go, go. The exact template is in START HERE, S.2.
4. **No fabrication.** Every metric must come from code and a saved file under `results/`. Never invent citations, manual sections, FAA/EASA references, prices or timings (Hard Rules, section 2.2).
5. **Verify, do not assume.** Do not claim a step succeeded until the user has pasted the output. Never assume a file is in place; have the user check with `dir`, `Select-String` or `Get-Content`.
6. **The user wins.** If the user's newest message contradicts this file, follow the user and tell them which line of this file to update.
7. **Keep this file alive.** At the end of every phase, produce an updated version of this file (or a precise diff), bump the version line, and have the user commit it to GitHub.
8. **Privacy note.** This file contains the user's local Windows and Mac paths (including usernames). Fine for a private repo; review before making any repo public.
9. **Close every reply with the exact next steps** (the user asked for this explicitly on 2026-11-10: "keep telling what are the exact next steps"): a short numbered list saying who does what next.

---

## 1. Status snapshot (read this first)

### 1.1 One-paragraph summary

EngineIQ is an explainable predictive-maintenance prototype for simulated aircraft turbofan engines (NASA C-MAPSS FD001, FD003). Built and measured: data layer, labels/splits/windows, 40 trained runs (4 models x 5 seeds x 2 datasets), accuracy (Phase 5), uncertainty with conformal widening (6), attribution and health states (7), a knowledge base of 13 license-checked documents / 162 chunks (8), hybrid retrieval with an evaluation (9), the explanation generator and validator with fake and replay clients (10, code only), the Axis 3 measurement over all 4 models x 200 test engines (11), the three-axis comparison with a generated `RESULTS.md` (12), `/v1/explain` in the service and an explanation panel in the dashboard (14, 15), and part of packaging (16: `tasks.py`, README, LIMITATIONS, MODEL_CARD, CI file). **Not done:** running a real LLM (Phase 10, moving to the Windows GPU laptop), human reviews and labels, NGAFID (13), Docker and GitHub. Test suite: 95 passed on the Mac (2026-11-10, 05:34 IST); coverage 54% of `src/`. The science so far: the models are indistinguishable on accuracy; uncertainty and RAG compatibility trade off; no winner is named.

### 1.2 Phase table

| Phase | What | Status | Notes |
|---|---|---|---|
| 0 | Bootstrap | DONE except Docker | `tasks.py` replaces make; CI file written but not run (no GitHub) |
| 1 | Data layer | DONE | Gate passed |
| 2 | EDA | SKIPPED (deliberate) | Flat sensors derived in Phase 3; sensor trends now measured in `results/phase8/sensor_trends.csv` |
| 3 | Labels, split, windows | DONE | 8 tests |
| 4 | Models and training | DONE | 40/40 runs, 0 failed |
| 5 | Accuracy | DONE | 0 of 24 test pairs distinguishable |
| 6 | Uncertainty | DONE | conformal widening; capped coverage higher than raw for every model |
| 7 | Attribution and health states | DONE | sensor map review PENDING |
| 7b | Minimal service + dashboard | DONE | |
| 8 | RAG knowledge base | DONE; reviews PENDING | 13 documents / 162 chunks (135 shared, 27 local-only); `reports/phase_8.md` |
| 9 | Retrieval | DONE; gold set unverified | bge-small-en-v1.5 + BM25 + RRF; `reports/phase_9.md` |
| 10 | Explanations + validator | CODE DONE; LLM run on Windows NEXT | `reports/phase_10.md`, START HERE S.3 |
| 11 | RAG evaluation, Axis 3 | DONE; relevance labels PENDING | `reports/phase_11.md` |
| 12 | Three-axis comparison | DONE (provisional Axis 3) | `RESULTS.md`, `reports/phase_12.md` |
| 13 | NGAFID anomaly module | NOT STARTED | data needs registration (human) |
| 14 | Full service (`/v1/explain`) | DONE (7 service tests pass on the Mac) | `reports/phase_14_15.md`; OpenAPI in `docs/openapi_v0.3.0.json` |
| 15 | Full dashboard | CODE DONE; manual look PENDING | |
| 16 | Packaging and docs | PARTIAL | done: tasks.py, README, LIMITATIONS.md, docs/MODEL_CARD.md, .github/workflows/ci.yml (never run), docs/openapi_v0.3.0.json, requirements.lock (101 packages); new code mypy- and ruff-clean; not done: Docker, GitHub, coverage 54% vs 80% target, about 38 mypy and 27 ruff findings in older code, an end-to-end `python tasks.py reproduce` run, renaming the two `app.py` files, removing the throwaway root scripts |

### 1.3 Next actions (in order)

1. **Phase 10 on Windows:** START HERE S.3 (copy the project from the Mac, fresh environment, tests, GPU check, Ollama, model, one engine, the 7-engine limited set, summary, spot-check, report).
2. **Human tasks:** START HERE S.5. Relevance labels first: they turn Axis 3 from provisional into evidence. Then the gold-set review, the authored-document review, the sensor-map review.
3. **Regenerate results** after labels or explanations change: `python -m engineiq.rag.eval_relevance` then `python tasks.py results`; update `reports/phase_11.md` and `phase_12.md`.
4. **Paper:** the finished IEEE paper (`docs/paper/`) covers two axes (accuracy, uncertainty). A three-axis version needs Phase 10 explanations and the relevance labels first (prompt P3, Mode B).
5. **Phase 16 leftovers:** GitHub (section 10.2), Docker, coverage from 54% towards 80% (tests for the training and plotting scripts), clean the older mypy/ruff findings, one end-to-end `python tasks.py reproduce` run, rename the two `app.py` files (open decision 7), move or delete the throwaway root scripts.
6. **Phase 13 (NGAFID):** only if the user registers and downloads the data.
7. **Housekeeping on the Mac:** delete `jobs/` and `tools/overnight_runner.sh` when no longer wanted; uninstall anything listed in `INSTALL_LOG.md` the user no longer needs.

### 1.4 Open decisions

| # | Decision | Status | Default / note |
|---|---|---|---|
| 1 | GitHub specifics | DEFERRED (user) | private repo `engineiq`; `.gitignore`, `.env.example` ready |
| 2 | RAG scale | IN EFFECT: RAG-lite (13 docs, 162 chunks, 20 gold queries, 40 relevance pairs) | recorded as a deviation |
| 3 | LLM for explanations | DECIDED in principle: local Ollama on the Windows GPU laptop (S20); exact model chosen from GPU memory at S.3 step 7 | `qwen2.5:7b` default (ESTIMATE that it fits 6-8 GB) |
| 4 | Embedding model | DONE: BAAI/bge-small-en-v1.5 (MIT, 512 tokens, 384 dims); 0 of 162 chunks truncated | |
| 5 | Presentation date and format | UNKNOWN | demo from cached explanations (dashboard shows "from cache") |
| 6 | Sensor-to-component map review | PENDING | keep UNREVIEWED flags |
| 7 | Rename the two `app.py` files | OPEN | not done (would break existing commands); decide before GitHub |
| 8 | Makefile substitute | DONE: `tasks.py` | |
| 9 | LightGBM displayed prediction | OPEN | keep point model + display guard |
| 10 | FAISS on macOS | RESOLVED: exact numpy search on macOS (`dense_backend: auto`), FAISS elsewhere | same ranking |
| 11 | C-MAPSS `readme.txt` | DECIDED by Claude with the user's delegation: included, local use only | reversible in `SOURCES.md` |
| 12 | Phase 10 scope | DECIDED (S23): 7 engines with GRU first; widen to the other models only if the first run works | S.3 steps 10-12 |
| 13 | Where the project lives after Phase 10 | OPEN: Windows only, Mac only, or both kept in sync (GitHub would make syncing easy) | keep the Mac copy as the reference until the Windows copy passes all tests |
| 14 | Coverage target (80%) | OPEN: write tests for the training/plotting scripts, or exclude them from the coverage measure and document it | decide in Phase 16 |

### 1.5 Human blockers

See START HERE S.5 and `reports/BLOCKERS.md`.

### 1.6 Headline results (all generated by code; the full tables are in `RESULTS.md`)

- **Accuracy:** official-test RMSE 14.14-14.90 (raw labels) for all 8 (dataset, model) combinations; 0 of 24 test-set model pairs distinguishable (paired engine bootstrap); 3 of 12 validation pairs are.
- **Uncertainty (90%, after split-conformal widening):** held-out validation coverage 0.882-0.903 (within 0.018 of nominal); raw-label test coverage 0.765-0.863; capped-label test coverage 0.878-0.896, higher than raw for every model (cap artifact). LightGBM: narrowest intervals (37.0 / 34.2 cycles FD001 / FD003) and lowest raw-test coverage (0.803 / 0.765).
- **Attribution:** globally (permutation importance, Phase 7) s11, s9, s12, s7 dominate the neural models. Locally (occlusion on the last window of all 200 test engines, Phase 11; the sensor that appears most often among each engine's top 3): FD001 Ps30 (s11) for all three neural models; FD003 P30 (s7) for CNN-LSTM, Ps30 (s11) for GRU, Nc (s9) for LSTM; LightGBM T50 (s4) in FD001 and T30 (s3) in FD003 (`results/phase11/axis3_per_engine.csv`). Component-level results rest on an unreviewed map.
- **Error shape:** arch-shaped; mean test error +6.7 to +10.1 cycles at true RUL 50-100, -18.8 to -21.7 above the cap.
- **Retrieval (20 draft queries, Mac, bge-small + numpy):** Recall@5 BM25 0.671, dense 0.592, RRF 0.671; MRR 0.696 / 0.626 / 0.698; no paired CI excludes zero. Do not claim RRF wins.
- **Axis 3 (4 models x 200 test engines, seed 42, RRF top 5):** sensor_hit@5 0.938-0.968 for all; evidence overlap neural-neural 0.68-0.80, LightGBM-neural 0.63-0.66; the tag proxy saturates (0.97-1.00, circular). Human labels PENDING.
- **New data finding:** FD003 training engines split exactly 56 / 44 by the direction of P30, phi, W31, W32, epr (all rise in the 44) and BPR (falls in the 44); the 56 match FD001. Reading the 44 as the fan-degradation mode is an inference, not ground truth.
- **LightGBM is deterministic:** its five seeds give identical results.
- **Engineering quality:** 95 tests pass (Mac); coverage 54% of `src/`; the new code (RAG, three-axis) is mypy- and ruff-clean; older code has about 38 mypy and 27 ruff findings.

---

## H. Project history, from the first idea to today (all generations)

**Reading note.** Exact dates of most earlier events were not recorded. The order within eras C to I is reconstructed from the phase order and the mistake notes; treat it as reliable in sequence but not in dates. Events marked "(known)" come directly from the project record; "(reconstructed)" means inferred from that record. Nothing here is invented detail beyond that.

### H.1 Lineage: every generation of the project and its documents

| Gen | Artifact | What it was | When |
|---|---|---|---|
| -1 | Earlier concept | A predictive-maintenance idea on NASA C-MAPSS using an XGBoost + LSTM + SHAP stack; scoped and planned in detail but never built (known) | Before the brief; date not recorded |
| 0 | `AGENT_BRIEF.md` | The 16-phase master build prompt written for an AI coding agent: mission, research question, hard rules, locked decisions, phase specs. The user asked Claude for the code and repo structure and chose to build it manually, step by step, with Claude (known) | Project start; date not recorded |
| 1 | The "capsule" | A long summary the user pasted into a new chat to carry state forward. It was TRUNCATED mid-sentence inside the Phase 8 spec ("...unit test a"), so Phases 9-16 survive only in condensed or reconstructed form (known). There may have been earlier capsules; only the last one is known | Shortly before generation 2 |
| 2 | `CONTEXT.md` draft | Full state through Phase 7b: results, code layout, deviations, mistakes, roadmap | Fri 2026-10-23, about 02:55 IST |
| 3 | `CONTEXT.md` v3 | Added the RAG design (Phases 8-11), compute/cost/hardware analysis, the decision register, the answered-questions log and the GitHub plan | 2026-10-23 |
| 3a | `EngineIQ_Research_Paper.md` (Mode A draft) | A full paper draft written from v3 with real numbers only; 35 `[PENDING]` placeholders; every reference marked `[VERIFY]`; includes a claim-to-source table and reviewer critique | 2026-10-23 |
| 4 | v4 | Adds the full history, a cold-start guide and a prompt pack | 2026-10-23 |
| 5 | v5 | Session of 2026-11-10 (day): paper finished, Phase 8 built, decisions S14-S19, corrected numbers | 2026-11-10 |
| 6 | v6 | Night of 2026-11-10: knowledge base finished, Phases 9, 11, 12 run, Phases 10, 14, 15 coded, part of 16, overnight runner, Phase 10 handed to Windows | 2026-11-10, about 03:00 IST |
| 7 | THIS FILE (v7) | Afternoon of 2026-11-10: overnight results recorded, type errors in the new code fixed, every section refreshed for the Windows handoff | 2026-11-10, afternoon IST |

**How the concept changed from generation -1 to 0 (reconstructed):** the brief locks LightGBM instead of XGBoost, three neural models instead of one LSTM, permutation importance plus occlusion instead of SHAP (it explicitly forbids SHAP/LIME), and adds uncertainty, RAG explanations, an anomaly module, a service and a dashboard. The reasons for each swap were not recorded; do not reopen them.

### H.2 Chronological narrative by era

**Era A: origin (known).** A C-MAPSS predictive-maintenance project was imagined and planned in detail (XGBoost + LSTM + SHAP) but not built. It became the seed of EngineIQ.

**Era B: the brief and the working method (known).** The user holds a 16-phase master prompt (AGENT_BRIEF) meant for an autonomous coding agent. Instead of running an agent, the user asked Claude for the code and the repository structure and asked to be walked through it slowly, one step at a time, confirming each step before the next. A one-off `make_structure.py` created the skeleton. This working method (exact steps, output pasted back, verify before moving on) is still in force (section 13). The brief's hard rules (no fabricated numbers or citations, no leakage, identical conditions, stop on failed gates, human blockers are not bugs, no secrets in the repo, small verifiable steps) govern everything.

**Era C: bootstrap and data, Phases 0-1.**
- Project skeleton, `pyproject.toml`, `configs/base.yaml`, config loader, seeding, logging, pytest (known).
- The brief says Python 3.11; the user runs 3.13.9 and chose to stay on it (known). No git by the user's choice (since reversed), and no `make`, so every command is `python -m engineiq.<module>` (known).
- Raw data came from the PHM Society mirror zip because the data.nasa.gov C-MAPSS page offers no downloads (known). 14 files landed in `data/raw/` (including FD002/FD004, `readme.txt`, the PHM08 PDF) with `CHECKSUMS.txt`; the loader reads only FD001/FD003; shapes were verified; the Phase 1 gate passed (known).
- Early friction: several files missing or misplaced (`seeding.py`, `logging_utils.py`, `gbm.py`, `check_phase3.py`), a nested `configs/configs` folder, and an unsaved replacement script (known). These are why every file placement is now verified.

**Era D: EDA skipped, labels, splits, windows, Phases 2-3.**
- Phase 2 (EDA) was deliberately skipped; flat sensors are derived programmatically (known). It is to be revisited before publication.
- Labels `RUL = max_cycle - cycle`, capped at 125; 80/20 split by engine (seed 42); scalers fit on training engines only; 30-cycle windows; 8 tests (known).
- Window counts differ from the brief's prototype numbers because of a different unit shuffle; totals match (known).

**Era E: models and training, Phase 4.**
- 40 runs in total (2 subsets x 4 models x 5 seeds); all 40 finished, 0 failed, no collapse (known). LightGBM is deterministic, so its five seed runs give identical results; it was trained by a separate script (known).
- Reproducibility was verified: same seed gives identical epoch logs; LightGBM `--force` identical (known).
- Timing mistakes: Claude claimed `train_seconds` was unaffected by laptop sleep (wrong; it is wall-clock including sleep) and gave a "90 minute" batch estimate against a real 16-hour wall clock (known). Reliable figures: a six-job seed-42 batch 18.9 min; one LSTM about 3.5 min; one LightGBM about 20 s.

**Era F: accuracy, Phase 5.** Bootstrap CIs, 12 paired-bootstrap comparisons, 8 figures. Result: no pair distinguishable (largest gaps 0.69 RMSE FD001, 0.43 FD003). The project's accuracy conclusion is therefore a null result, deliberately (known).

**Era G: uncertainty, Phase 6 (the hardest phase).**
1. Raw MC Dropout intervals were found badly overconfident (about 62-67% validation, 49-60% test coverage at a nominal 90%).
2. LightGBM intervals first appeared "roughly calibrated". Claude misread the validation coverage and printed a "roughly calibrated" verdict from coverage alone (known mistake).
3. Inspection showed the real cause: LightGBM's upper quantile heads (0.9, 0.95, 0.975) had stopped at iteration 1 and predicted exactly 125.0 everywhere, because about 30% of labels equal the cap so the boosting start value was 125.
4. Three fixes were tried on FD001 seed 42: A (start at 0, `boost_from_average=False`), B (initialise from point predictions), C (point plus validation-residual quantile). A won on validation pinball loss only. All 10 LightGBM (dataset, seed) runs were retrained.
5. **Every LightGBM interval number from before the fix was declared invalid**, including the earlier "roughly calibrated" verdict.
6. Conformal widening was added for all models identically; both before and after numbers are kept.
7. Test coverage still fell short on raw labels. A post-hoc check (`check_capped.py`) showed the shortfall is largely a label-ceiling artifact (11/100 FD001 and 15/100 FD003 test engines have true RUL above 125). It was used only to explain, not to tune.

**Era H: attribution and health states, Phase 7.**
- Permutation importance on validation windows (caveat: models were early-stopped on those engines), stability analysis (Kendall tau, top-5 agreement), occlusion for local explanations, health states (Healthy > 100, Warning 30-100, Critical < 30).
- The sensor-to-component map was written as engineering judgment, flagged UNREVIEWED; s6 and s10 were added after an "unmapped" FD003 importance of 0.7-0.9 was traced to them; s12 matters most for the FD003 Combustor result. Human review is pending.
- Claude's mistake here: guessed the `build_model` signature (passed one model's config instead of the whole section); fixed.

**Era I: minimal service and dashboard, Phase 7b.**
- Before building it, Claude repeatedly asked a build-order question the user never answered; the user simply proceeded ("service first, then RAG") (known mistake pattern).
- The FastAPI service (`/v1/health`, `/v1/engines`, `/v1/predict`) and the Streamlit dashboard were built; the dashboard calls the API only.
- Findings during manual checks on FD001 engine 34 (true RUL 7): GRU interval 0-28 with the old constant band, then 0-26 with the conformal interval (Claude had wrongly promised "much narrower"); LightGBM showed prediction 8.9 against interval 0-8, which led to the display guard that widens the displayed interval to contain the displayed prediction.
- **The two-`app.py` incident:** the user pasted service code into the dashboard file while the old service code stayed in the service file, so Streamlit ran a FastAPI app and returned `{"detail":"Not Found"}` for hours. It was fixed by writing both files from the terminal with here-strings. Related incidents: a YAML file corrupted by stray text from a different edit (fixed by replacing it whole), and long hand-pasted blocks being truncated (use the Copy button or the terminal).
- Another Claude slip: a "no FastAPI" check that wrongly expected zero matches (the dashboard docstring mentions FastAPI).
- The user confirmed the minimal service and dashboard work.

**Era J: hand-off and the first context file (known).** Because the capsule was truncated, Phases 9-16 were reconstructed in condensed form. A first `CONTEXT.md` draft (generation 2) was written at about 02:55 IST on 2026-10-23, listing UNCONFIRMED items (the Phase 7b report saved? the full test suite at 21 passed?).

**Era K: the session of 2026-10-23.**
1. The draft was pasted back; Claude summarised and asked for `dir reports` and `pytest` output. The user instead stated "before rag everything is complete now" (so those items are user-asserted, not output-verified).
2. Claude explained the RAG pipeline end to end (Phases 8-11), then answered a run of the user's "what if" questions: will RAG cost money, is the knowledge base confirmed (it is not), paid online GPUs, a smaller "RAG-lite" (proposed, never explicitly accepted), i3 versus i7 hardware, laptop stress, how a paid API works, the clarification that nothing is trained in RAG, INR cost for two uses, a college GPU, a live load walk-through, non-RAG alternatives, whether the LLM loads the laptop, and running the LLM on the i3 for the i7 (section 14 has the answers).
3. **Decisions:** keep RAG; everything runs on the i7 laptop; the project goes to GitHub; LLM provider stays open (section 3.2).
4. Claude wrote `CONTEXT.md` v3 (generation 3), then a research-paper prompt; the user ran it and Claude produced the Mode A paper draft (generation 3a).
5. This v4 file was requested to cover the whole history and to make cold starts exact.

**Era L: the session of 2026-11-10 (known).**
1. The mentor asked for: a format like related papers, a real related-work section, 1-2 fewer pages, a stronger paper and comparisons with published results. Claude found the closest papers (conformal RUL on C-MAPSS already exists, so the novelty is the cap's effect on coverage, the quantile failure and the controlled multi-seed comparison) and wrote an IEEE two-column paper.
2. The user connected the project folder from a MacBook Air and chose: Mac now, Windows later; anonymous paper; PHM08 option B; skip GitHub for now.
3. Claude filled every placeholder in the paper from `results/`, recomputed every number that had no saved source (`results/paper/`), found and fixed several wrong numbers carried in this file, and delivered the paper (`docs/paper/`).
4. Claude saved this file, wrote `.gitignore` and `.env.example`, checked the RAG dependencies, verified the sensor units against the PHM08 PDF, and built Phase 8 (schema, loader, chunker, tagger, build script, 21 tests, report).
5. The Mac environment was set up (42 passed after adding the missing service packages to `pyproject.toml`). The user downloaded three license-checked sources (two NASA NTRS reports by curl, the N-CMAPSS paper in a browser after curl was refused).
6. **Night of 2026-11-10 (user asleep; "do the rest yourself").** Claude checked the authored docs against their sources, included the dataset readme locally, wrote six synthesized notes, dropped PDF end matter, built Phase 9 (retrieval, query builder, gold set, evaluation), then Phase 10 code (prompt, clients, validator, generation), the Axis 3 script (Phase 11), the three-axis comparison and generated `RESULTS.md` (Phase 12), `/v1/explain` and the dashboard panel (14-15) and part of Phase 16 (tasks.py, README, LIMITATIONS, MODEL_CARD, CI file).
7. Mac-only steps ran through the overnight runner the user started (`tools/overnight_runner.sh`). Two OpenMP segmentation faults (FAISS + PyTorch; PyTorch + LightGBM) were fixed by a numpy backend on macOS and one model per process.
8. At 02:37 the user decided to move Phase 10 to the Windows GPU laptop and asked for the v6 handoff (START HERE S.3). The user went to sleep leaving the Mac awake with the runner open.
9. Overnight jobs 005-008 ran between 05:33 and 05:35 IST (S.0 table). At 06:00 Claude's scheduled check-in read the logs, but the Mac disconnected from the session right after, so the results could not be written into this file until the afternoon.
10. **Afternoon of 2026-11-10:** the user asked to "extensively update the context md file". Claude fixed the type-checker findings in the new code (verified in its workspace), recorded the overnight results and refreshed every section of this file (v7). The runner had been stopped by then (last heartbeat 14:54 IST).

### H.3 Rationale index: why things are the way they are (do not undo without evidence)

| Decision / fact | Why | Where the evidence lives |
|---|---|---|
| RUL cap 125; raw labels primary on the official test | Standard practice; but cap mass (about 30%) broke LightGBM and creates a label-ceiling coverage artifact; reporting both keeps it honest | Section 7.4; `check_capped.py` |
| LightGBM trained by a separate script and quantile fix A | Quantile heads with the default start value froze at 125; A chosen on validation pinball only | Section 7.4 |
| Conformal applied identically to all models, before and after kept | Fairness across models; transparency about calibration | `results/phase6/uncertainty_table.csv` |
| No accuracy winner named | All 12 paired-bootstrap pairs straddle zero | Section 7.3 |
| Permutation importance on validation windows | Official test has only 100 windows (too noisy); caveat that models were early-stopped on validation engines | Section 7.5 |
| Occlusion for local explanations, no SHAP/LIME | Locked by the brief | Section 2.3 |
| Sensor-to-component map UNREVIEWED | Written as engineering judgment; low confidence on s6, s10, s12, s15, s17 | `configs/sensor_to_component.yaml` |
| Service uses the seed-42 model, a single constant q, and a display guard | Simplicity for the minimal service; LightGBM point and quantile heads are separate models | Section 6.5 |
| Streamlit calls the API only | A separate frontend team will later build on the same OpenAPI contract | Section 2.3 |
| Phase 2 skipped | Flat sensors are derived programmatically in Phase 3 | Section 3.1 (B3) |
| Python 3.13.9, not 3.11 | The user's decision; do not push reinstalling | Section 3.1 (B2) |
| RAG kept; nothing in RAG is trained | The research question includes Axis 3; citation traceability needs retrieval, which fine-tuning would destroy | Sections 3.2 (S1, S7), 9.1 |
| Everything on the i7 | The user's final decision; the i3 is too weak and network hops add risk | Section 3.2 (S2, S11) |
| GitHub, private first | Safe keeping and sharing; licenses of documents and data unverified | Sections 4.3, 10.2 |
| Axis 3 comes after Phase 11, so Phase 12 follows RAG | Axis 3 needs RAG output | Section 1.2 |
| Every heavy step runs in its own Python process | PyTorch, LightGBM and FAISS each bring an OpenMP runtime; two combinations crashed on macOS | `jobs/done/002_*.log`, `tasks.py`, section 12 |
| Exact numpy dense search on macOS, FAISS elsewhere | FAISS + PyTorch segfaulted on the Mac; with 162 chunks exact search is instant and gives the same ranking | `src/engineiq/rag/index.py` (`resolve_backend`), section 7B |
| Relevance stored as (doc_id, anchor phrase), not chunk ids | Chunk ids change when the corpus is rebuilt; anchors survive re-chunking; an anchor that matches nothing is an error | `data/knowledge_base/gold_retrieval.jsonl`, `eval_retrieval.py` |
| Tag-based Axis 3 proxy kept but secondary | The same sensor-to-component map tags chunks and queries' sensors (circular, limitation h) and it saturates near 1.0 | `results/phase11/axis3_summary.csv` |
| Human relevance labels are the primary Axis 3 evidence | The automatic metrics cannot separate the models | `reports/phase_11.md` |
| Dataset readme included, local only | It is the only source naming the FD003 fault modes; same terms as the PHM08 paper (option B) | `data/knowledge_base/SOURCES.md` |
| The prompt version includes a hash of the prompt file | Any wording change gives a new version id saved with each explanation; never edit a prompt silently | `src/engineiq/rag/prompts.py` |
| Disclaimer added by code, not by the LLM | Rule R7 must hold even if the model forgets it | `src/engineiq/rag/generate.py` |
| True RUL never sent to the LLM | It would leak ground truth into the explanation | `generate.py`, `service/app.py` |
| Cached explanation served only if within 0.5 cycles of the live prediction | An explanation must describe the prediction actually shown | `service/app.py` (`/v1/explain`) |
| `RESULTS.md` generated, never hand-edited | Hard Rule 1 (no untraceable numbers) | `src/engineiq/evaluation/three_axis.py` |
| Phase 10 on Windows | A local LLM needs a GPU; the Mac has none suitable and Claude cannot install software there | Section 3.2 (S20) |

### H.4 Things that look odd but are intentional

- Throwaway scripts in the project root (`check_*.py`, `show_runs.py`, `make_structure.py`): diagnostics from earlier phases; to be moved or deleted before the repo is shared.
- `train_seconds` in the run metadata is not a speed measurement.
- The dashboard text says the interval "still under-covers on some test engines": this is the honest finding, not a bug.
- Phase 12 (comparison) is built after the RAG phases even though the original capsule listed it earlier.
- Local occlusion examples in `results/phase7/` exist for one model and one seed only; occlusion for all four models on all 200 test engines now exists in `results/phase11/occlusion/` (seed 42).
- `data/knowledge_base/processed/chunks_local.jsonl` and `data/knowledge_base/raw/` are git-ignored on purpose (local-use-only sources).
- `rag.llm.provider: replay` and `model: TBD` in the config are deliberate: until Phase 10 sets a real model, `/v1/explain` answers 503 unless a saved explanation exists.
- `results/phase9/smoke_hashing/` holds a pipeline smoke test with a fake embedder; its numbers mean nothing and are never reported.
- `data/knowledge_base/relevance_labels.csv` has an empty `label_0_1_2` column: the human fills it in.
- LightGBM's seed standard deviation is exactly 0 (deterministic training), not a bug.
- `tag_precision` near 1.0 for every model is not a success: the proxy is circular and saturated.
- `jobs/` and `tools/overnight_runner.sh`: the overnight job runner of 2026-11-10; safe to delete.
- Earlier run metadata records the commit identifier as "unavailable" because git did not exist yet.

---

## 2. Mission, hard rules, locked decisions, limitations

### 2.1 Mission

**EngineIQ** is an explainable predictive-maintenance system for aircraft turbofan engines, built from NASA C-MAPSS simulated data. The user (Milind; Windows laptop; new to the tooling; needs exact click/paste instructions, one step at a time) follows a 16-phase master build prompt ("AGENT_BRIEF", originally written for an AI coding agent) but builds it manually with Claude, step by step, in a local folder.

The finished system must:
1. Predict Remaining Useful Life (RUL) with four models: LSTM, GRU, 1D-CNN+LSTM (PyTorch) and LightGBM.
2. Attach an uncertainty interval to every prediction.
3. Say which sensors drove each prediction and map RUL to a health state.
4. Produce a citation-grounded maintenance explanation using a RAG layer.
5. Compare the four models on three axes: accuracy, uncertainty quality, RAG compatibility.
6. Include a separate NGAFID real-flight anomaly-detection module (never merged into the RUL pipeline).
7. Expose everything through a FastAPI service and a Streamlit dashboard, with tests, Docker, CI and docs.

**Research question:** "Does the model that predicts RUL most accurately also give the most trustworthy uncertainty and the most useful, retrieval-compatible explanations, or do the three qualities favor different models?"

"Production level" = reproducible, tested, typed, containerized, documented, every number traceable to a script. It is NOT certified for real aircraft use (README and UI must say so). The user is interested in research publication and will also present the project to a teacher.

### 2.2 HARD RULES (apply always)

1. **No fabricated numbers.** Every metric must be generated by code and saved under `results/`. If a run fails, report the failure.
2. **No fabricated citations or documents.** The RAG corpus may only contain documents actually fetched or user-provided, each recorded in `data/knowledge_base/SOURCES.md` (title, URL, license, date retrieved). Unclear license = exclude and say so. Never invent manual sections (e.g. "AMM 72-31-00"), FAA/EASA references, or paper claims.
3. **No data leakage.** Scalers fit on training engines only. Splits by engine unit, never by row. Use assertions.
4. **Identical conditions for the four models** (windows, split, RUL cap, seeds, evaluation code). Deviations (LightGBM engineered features) documented in `docs/MODEL_CARD.md`.
5. **Stop on failed gates.** If acceptance fails, write `reports/phase_N_FAILURE.md`; do not continue with placeholders.
6. **Human blockers are not bugs.** Mark `BLOCKED_ON_HUMAN` in `reports/BLOCKERS.md`, build around them with clean interfaces and synthetic fixtures. Never fake missing data.
7. **Secrets never enter the repo.** API keys come from env vars; ship `.env.example`; git-ignore `.env`. (Now critical: the project is going to GitHub.)
8. **Small verifiable steps.** After each phase: run checks, write `reports/phase_N.md` (built, exact commands, acceptance PASS/FAIL, key numbers copied from generated files with path cited, deviations, open issues).

### 2.3 LOCKED decisions (do not re-litigate)

| Topic | Decision |
|---|---|
| Datasets | C-MAPSS FD001 and FD003 only (no FD002, FD004, N-CMAPSS) |
| Models | LSTM, GRU, 1D-CNN+LSTM (PyTorch); LightGBM on engineered window features |
| Window | 30 cycles |
| RUL label | `RUL = max_cycle(unit) - cycle`, capped at 125 (configurable) |
| Split | 80/20 by engine unit, seed 42; plus 5 training seeds (42-46) for neural models |
| Uncertainty | MC Dropout (neural), quantile regression (LightGBM) |
| Attribution | Permutation importance (global) + occlusion (local). No SHAP/LIME |
| Health states | Healthy RUL > 100; Warning 30 <= RUL <= 100; Critical RUL < 30 (configurable) |
| RAG | FAISS dense + BM25, fused with Reciprocal Rank Fusion (k=60); small curated corpus of 20-40 docs. **As built:** 13 documents (RAG-lite size, S21); exact numpy search instead of FAISS on macOS only (same ranking) |
| NGAFID | Separate anomaly-detection module, never merged into the RUL pipeline |
| UI | Streamlit dashboard calls the FastAPI service ONLY; a separate frontend team will later build against the same OpenAPI contract, so keep it clean and stable |
| Python | Brief says 3.11; the user runs 3.13 (3.13.9 on Windows, 3.13.18 on the Mac; documented deviation; do not push to reinstall 3.11; CI file pins 3.13) |

### 2.4 Limitations that MUST appear in LIMITATIONS.md and in the UI

1. C-MAPSS is a physics-based simulation, not real flight data.
2. The knowledge base is small and curated; retrieval quality does not generalize beyond it.
3. Axis 3's automatic proxy depends on author-defined sensor-to-component tags.
4. FD003 has two fault modes (HPC, fan) but no per-engine fault labels; never claim per-engine fault-mode ground truth.
5. Model accuracy differences are small relative to seed variance; conclusions are limited accordingly.
6. LLM output can be wrong even with citations; the validator checks that sources exist and were retrieved, not that the reasoning is correct.
7. Not certified for aviation maintenance decisions.

**Limitations discovered while building (add these too):**
- (a) RUL cap 125: models can never predict above 125 while official test RULs reach about 145, so the highest-RUL test engines are always under-predicted (partly why test RMSE > validation RMSE).
- (b) The cap puts about 30% of training windows exactly at the label ceiling; this broke naive LightGBM upper-quantile heads.
- (c) Mid-life (true RUL 30-100) is where all models over-predict most.
- (d) The raw-label test coverage shortfall of conformal intervals is largely a label-ceiling artifact (test engines with true RUL > 125); see Phase 6.
- (e) The sensor-to-component map is author engineering judgment, UNREVIEWED by a human; component-level results (especially Combustor in FD003) rest on low-confidence tags.
- (f) The service uses the seed-42 model only; interval q is fitted on all validation engines; there is a single constant conformal q per (dataset, model, seed).
- (g) NEW (RAG design): the retrieval gold set and relevance labels have a single annotator (the user) and a small n, so retrieval and Axis 3 conclusions carry wide uncertainty.
- (h) NEW (RAG design): if sensor-to-component tags are used both to build retrieval queries and to score retrieval relevance, the Axis 3 automatic proxy is circular (section 8.6).
- (i) NEW 2026-11-10: the knowledge base is RAG-lite size (13 documents) and two of its sources are local-use only (PHM08 paper, dataset readme).
- (j) NEW 2026-11-10: on 20 draft queries BM25, dense and RRF retrieval are statistically indistinguishable.
- (k) NEW 2026-11-10: Axis 3 uses one seed (42); its automatic metrics saturate; human labels pending.
- (l) NEW 2026-11-10: LightGBM training is deterministic, so its five seeds are effectively one run.
- (m) NEW 2026-11-10: small numeric differences between machines (LightGBM FD003 predictions differed by up to about 1.4 cycles between Windows and macOS/Linux) can reorder near-tied sensors; cached explanations are tied to the machine's prediction (0.5-cycle tolerance).

`LIMITATIONS.md` in the project root lists all of these (16 numbered items) in plain language; keep both in step.

### 2.5 Definition of Done

`make reproduce` (or the Windows equivalent) runs raw data to `RESULTS.md` with no manual steps; docker-compose serves API and dashboard and `/v1/explain` returns a grounded, validated explanation for any FD001/FD003 engine; a three-axis table exists with seeds, CIs, controls and a data-driven conclusion; all tests pass with coverage >= 80% of `src/`; every limitation is documented; every human blocker is resolved or visibly marked pending; no metric, citation or source that cannot be traced to a file or script.

**Status against the Definition of Done (2026-11-10):**

| Item | Status |
|---|---|
| Raw data -> `RESULTS.md` with no manual steps | `python tasks.py reproduce` exists but has never run end to end (long: retrains everything) |
| docker-compose serving API and dashboard | NOT STARTED |
| `/v1/explain` returns a grounded, validated explanation | Endpoint DONE; needs Phase 10 (an LLM or saved explanations) |
| Three-axis table with seeds, CIs, controls, data-driven conclusion | DONE (`RESULTS.md`), provisional on Axis 3 |
| All tests pass; coverage >= 80% | 95 pass; coverage 54% |
| Every limitation documented | DONE (`LIMITATIONS.md`, section 2.4) |
| Human blockers resolved or visibly pending | Visibly pending (`reports/BLOCKERS.md`, START HERE S.5) |
| Every number and source traceable | DONE for everything generated so far (results files, `SOURCES.md`) |

---

## 3. Decision register

Legend: L = locked by brief (see 2.3); B = build decision made earlier; S = decision or discussion outcome from the sessions of 2026-10-23 (S1-S13) and 2026-11-10 (S14 onward).

### 3.1 Build decisions (earlier generations)

| ID | Decision | Status |
|---|---|---|
| B1 | No git, no pre-commit | SUPERSEDED by S3 (GitHub) |
| B2 | Stay on Python 3.13.9 rather than install 3.11 | DECIDED (do not push to reinstall) |
| B3 | Phase 2 (EDA) skipped; flat sensors derived programmatically | DECIDED; revisit before publication |
| B4 | LightGBM quantile heads use `boost_from_average=False` ("variant A"), chosen on validation pinball loss only | DECIDED (fix for the frozen upper-head bug) |
| B5 | Conformal calibration applied identically to all models; before/after both reported; raw labels are primary | DECIDED |
| B6 | Service: seed-42 model, interval q from all validation engines, display guard so the interval contains the displayed prediction | DECIDED |
| B7 | Permutation importance measured on validation windows against capped labels | DECIDED (caveat: models were early-stopped on those engines) |
| B8 | Sensor-to-component map is engineering judgment, UNREVIEWED; s12 matters most (drives the FD003 Combustor result) | DECIDED; review PENDING |
| B9 | LightGBM trained via a separate script `run_gbm.py` | DECIDED (deviation from the brief's `--model lightgbm`) |

### 3.2 Decisions and discussion outcomes (2026-10-23 and later)

| ID | Topic | Outcome | Status |
|---|---|---|---|
| S1 | Keep RAG? | User: "we will keep the RAG". Non-RAG alternatives (templates, rule-based, fixed lookup, hybrid, LLM without retrieval) were laid out and NOT chosen | DECIDED |
| S2 | Where does everything run? | User: "it is final, I will do everything on my i7 laptop". The i3 is not used (not even as an LLM server) | DECIDED |
| S3 | Version control | User: everything goes on GitHub "for safe keeping and sharing" (replaces "no git") | DECIDED (details PENDING: account, Git install, repo visibility) |
| S4 | The user's main design concern | RAG must not put heavy load on the laptop. Design consequence: only the LLM generation step may be heavy; keep it small, move it off-box, or pre-generate | DECIDED (constraint) |
| S5 | LLM that writes explanations | Local ollama on the i7 / paid API / college GPU were compared. Resolved by S20: local Ollama on the Windows laptop's GPU; exact model chosen from its GPU memory | DECIDED in principle (S20) |
| S6 | RAG scale | Claude proposed "RAG-lite" (8-12 docs, about 100-200 chunks, 15-20 retrieval gold labels, 30-40 relevance labels, 10-15 spot-checks; same FAISS+BM25+RRF pipeline and same integrity rules). The user did not explicitly accept or reject it | SUPERSEDED by S19/S21 |
| S7 | Fine-tuning | Clarified: RAG trains nothing; the LLM's weights never change; knowledge is pasted into the prompt at query time. Fine-tuning is NOT planned (too costly, corpus too small, would destroy citation traceability) | DECIDED by design |
| S8 | API budget | The user would use a paid API at most twice: once while building and once for a one-day presentation to a teacher. Claude's estimate is about INR 100-500 total (ESTIMATE). The user has not bought or chosen anything | OPEN |
| S9 | Presentation-day safety | Pre-generate and save explanations for a handful of engines, cache models offline, and let the API serve saved explanations when the LLM is unreachable (dashboard still calls the API only) | BUILT (cache-first `/v1/explain`, 2026-11-10); the explanations themselves come from Phase 10 |
| S10 | College GPU | Free option if accessible; five questions to ask the college (section 9.6); not yet asked | OPEN |
| S11 | i3 laptop as LLM server over the LAN | Technically possible (ollama with `OLLAMA_HOST=0.0.0.0`) but slow and network-fragile; superseded by S2 | REJECTED |
| S12 | Pre-RAG work | User: "before rag everything is complete now" | DONE (user-asserted) |
| S13 | `CONTEXT.md` upkeep | Keep this file in the repo root and refresh it at the end of each phase | IN EFFECT (v5, v6, v7 on 2026-11-10) |
| S14 | Machine (2026-11-10) | User: "Mac now, Windows later". Work in the MacBook Air folder with macOS commands; keep everything cross-platform. Supersedes S2 for now | DECIDED |
| S15 | GitHub (2026-11-10) | User: skip GitHub for now; `.gitignore` and `.env.example` written anyway | DECIDED (deferral) |
| S16 | PHM08 PDF (2026-11-10) | Option B: local use only; the PDF and its chunks (`processed/chunks_local.jsonl`) are git-ignored | DECIDED |
| S17 | Paper authors (2026-11-10) | Anonymous for double-blind review; no repository link | DECIDED |
| S18 | Paper scope (2026-11-10) | Two-axis IEEE paper (accuracy, uncertainty; attribution secondary), RAG left out; for an IEEE-style ML conference and the college report | DECIDED |
| S19 | RAG scale (2026-11-10) | Follow the original plan (brief: 20-40 documents); RAG-lite only if sources are too scarce and the user agrees | DECIDED |
| S20 | Phase 10 machine (2026-11-10, 02:37) | User: move Phase 10 to the Windows laptop because it has a GPU; Claude completes everything else and writes this handoff | DECIDED |
| S21 | RAG scale in practice (2026-11-10) | 13 documents / 162 chunks (RAG-lite size): only five license-checked sources could be obtained, plus authored notes. The user delegated the night's decisions ("do the rest yourself") but did not explicitly accept RAG-lite; growing the corpus later is a config-free rebuild (`python tasks.py kb retrieval`) | IN EFFECT (revisit) |
| S22 | Overnight runner (2026-11-10) | User approved Claude running Mac-only steps unattended; Claude writes jobs into `jobs/queue/`, the user-started `tools/overnight_runner.sh` runs them. Installing software through it was blocked by Claude's safety check | DECIDED (temporary) |
| S23 | Phase 10 test scope (2026-11-10) | User: test with a limited set of engines rather than everything (7 engines, GRU: FD001 25/34/43, FD003 25/37/82/54) | DECIDED |
| S24 | Install record (2026-11-10) | User: keep a record of everything installed so it can be deleted later -> `INSTALL_LOG.md` in the project root, with removal commands, kept current | DECIDED |
| S25 | Embedding model (2026-11-10) | BAAI/bge-small-en-v1.5 (MIT, 512-token input, 384 dimensions); model card checked; 0 of 162 chunks truncated on the Mac | IN EFFECT (Claude's choice, not objected to) |
| S26 | Dataset readme (2026-11-10) | Included, local use only, because it is the only source naming the FD003 fault modes (the user asked "what difference would it make" and delegated: "check again yourself and proceed") | DECIDED (by delegation; reversible) |
| S27 | Process isolation (2026-11-10) | Every heavy step in its own Python process; numpy dense search on macOS (`dense_backend: auto`) after two OpenMP segmentation faults | DECIDED (technical) |
| S28 | Overnight scope (2026-11-10) | User: "cover the maximum amount of work you can without my input"; Phase 10 code was written but no LLM run (no LLM available); everything else that needs no human was finished | DONE |
| S29 | Final CONTEXT refresh (2026-11-10 afternoon) | User: "extensively update the context md file" -> this v7 | DONE |

---

## 4. Environment, hardware, tooling, GitHub

### 4.1 Machines, shells and environments

**Two machines hold the project (see 4.3b).** All commands run FROM the project root (`configs/base.yaml`, `data/raw` and every results path are relative).

| | Windows i7 laptop (Phase 10 next) | MacBook Air (all work of 2026-11-10) |
|---|---|---|
| Project root | `C:\Users\ms_20\Desktop\engineiq` (OLD copy from before the Mac move; replace it with the Mac copy, START HERE S.3 step 1) | `/Users/parthkrishangoswami/Desktop/engineiq` (current reference copy) |
| Shell | PowerShell in the VS Code terminal; execution policy `RemoteSigned` (CurrentUser) already set | Terminal (zsh); the user's prompt shows `(base)` from conda as well, harmless |
| Python | 3.13.9; venv `.venv`, activate `.venv\Scripts\Activate.ps1` | 3.13.18 (Homebrew); venv `.venv`, activate `source .venv/bin/activate` |
| Packages | Old `.venv` from before 2026-11-10 (torch 2.14.1+cpu, lightgbm 4.7.0, pandas 3.0.6, ...); recreate it fresh (S.3 step 2) | Everything in `pyproject.toml`; exact versions in `requirements.lock` (101 packages) |
| Dense search | FAISS (`dense_backend: auto`) | exact numpy (`dense_backend: auto`) |
| Model caches | none yet (the embedding model downloads on first use) | `~/.cache/huggingface/hub/models--BAAI--bge-small-en-v1.5` (about 130 MB) |

- **Install everything:** `pip install -e ".[dev]"` (since 2026-11-10 `pyproject.toml` lists all runtime packages, including fastapi, uvicorn, httpx, streamlit, requests, pymupdf, rank_bm25, faiss-cpu and sentence-transformers). CPU-only PyTorch is enough: the GPU matters only for the LLM, which Ollama runs by itself.
- **Key versions on the Mac (`requirements.lock`):** torch 2.15.0, lightgbm 4.7.0, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, pydantic 2.14.3, fastapi 0.162.2, uvicorn 0.54.0, httpx 0.28.1, streamlit 1.67.0, pymupdf 2.1, rank-bm25 0.2.2, faiss-cpu 1.15.1, sentence-transformers 6.2.0, transformers 5.22.2, tokenizers 0.23.3, pytest 9.2.0, ruff 0.17.4, mypy 2.4.1.
- **Task runner (no `make`):** `python tasks.py --list`; every step is also runnable as `python -m engineiq.<package>.<module>`.
- `pyproject.toml`: setuptools, `requires-python >=3.11`, package `engineiq` version 0.1.0 under `src/`; dev extras pytest, pytest-cov, ruff, mypy, pandas-stubs, types-PyYAML; ruff line length 100; mypy `ignore_missing_imports` + `check_untyped_defs`; pytest `testpaths = tests`, `addopts = -q`.
- **Code layout rules:** library code in `src/engineiq/` (installed editable); notebooks thin; every script runnable via `python -m engineiq.<module>`; type hints; docstrings on public functions.
- **Environment variables** (`.env.example`; the real `.env` is git-ignored): `ENGINEIQ_API` (dashboard -> service URL, default `http://127.0.0.1:8000`), `ENGINEIQ_LLM_KEY` (only for a paid/hosted LLM; the variable name is configurable as `rag.llm.api_key_env`). Ollama needs no key.
- **Claude's own Linux workspace** (reached through the desktop app, isolated from the user's system): a Python 3.13 venv used to run the tests that do not need PyTorch; it cannot reach Hugging Face, NASA, MDPI or the PyTorch download site, so anything needing the trained neural models or the embedding model must run on the user's machine.

### 4.2 Hardware (user owns two laptops plus the MacBook Air)

| Machine | CPU | Notes |
|---|---|---|
| **i7 laptop (primary, DECIDED: everything runs here)** | Intel Core i7-14650HX: 16 cores (8 performance + 8 efficiency), 24 threads, high-power HX part | RAM: UNKNOWN. NVIDIA GPU: UNKNOWN (many laptops with this CPU have an RTX 4050/4060-class GPU, which ollama would use automatically). Ask the user to check (commands in 9.5) |
| i3 laptop (NOT used) | Intel Core i3, 7th gen, U-series (typically 2 cores / 4 threads; exact model UNKNOWN) | No useful GPU assumed; rejected even as an LLM server (S11) |

UNCONFIRMED: which laptop ran the earlier model training (Claude asked, the user did not answer). The recorded training timings (section 7.3) are therefore not tied to a specific CPU.

**Update 2026-11-10:** the user said the Windows i7 laptop HAS a GPU (model and memory still UNKNOWN; `nvidia-smi` at START HERE S.3 step 5 answers it). A MacBook Air (Apple Silicon; RAM not recorded) was used for all work on 2026-11-10. The i3 laptop stays unused.

### 4.3 GitHub (DECIDED in principle; DEFERRED by the user on 2026-11-10, S15)

- The user wants the whole project on GitHub for safe keeping and sharing. Previously there was no git: `_git_sha()` returns "unavailable" and the metadata of every run so far records that. After `git init` and a commit, new runs record the real SHA; old results keep "unavailable" (document this).
- UNCONFIRMED: whether Git for Windows is installed, whether the user has a GitHub account, repo name, visibility.
- Recommended (PROPOSED): private repo until the data/document licenses in `SOURCES.md` are reviewed; `.gitignore` and `.env.example` before the first commit; check for files above GitHub's 100 MB limit; do not commit raw third-party data or PDFs whose redistribution terms are unverified. Full plan and commands in section 10.2.

### 4.3b Machines in use since 2026-11-10

| Machine | Path | Used for |
|---|---|---|
| MacBook Air (Apple Silicon), Python 3.13.18 (Homebrew), `.venv` | `/Users/parthkrishangoswami/Desktop/engineiq` | Everything on 2026-11-10 (Phases 8-16 work); embedding model cached in `~/.cache/huggingface` |
| Windows i7-14650HX laptop, Python 3.13.9, GPU (model and memory UNKNOWN until `nvidia-smi`) | `C:\Users\ms_20\Desktop\engineiq` (old copy from before the Mac move; replace with the Mac copy, START HERE S.3 step 1) | Phase 10 (local LLM with Ollama), then possibly everything |
| Claude's Linux workspace | (internal) | Tests without PyTorch, file edits; cannot reach Hugging Face or NASA |

Everything is cross-platform: `tasks.py` replaces make; paths are relative to the project root; only the dense-search backend differs by OS (`dense_backend: auto`).

### 4.4 Network and offline notes (matter for the presentation)

- The embedding model and any ollama model must be downloaded once (internet needed), then can run offline from cache.
- A paid API needs internet at call time. A college GPU server may only be reachable from the campus network or VPN. Classroom wifi can fail. Hence S9: pre-generate and save explanations.

---

## 5. Dataset facts and sensor reference

### 5.1 Raw files (verified)

Raw files: no header, whitespace-separated, 26 columns `unit, cycle, op1, op2, op3, s1..s21`.

| File | Shape |
|---|---|
| train_FD001 | (20631, 26) |
| test_FD001 | (13096, 26) |
| RUL_FD001 | (100, 1) |
| train_FD003 | (24720, 26) |
| test_FD003 | (16596, 26) |
| RUL_FD003 | (100, 1) |

`data/raw/` has all 14 downloaded files (including FD002/FD004, `readme.txt`, "Damage Propagation Modeling.pdf"); the loader reads only FD001/FD003.

- **FD001** = one operating condition, one fault mode (HPC degradation).
- **FD003** = one operating condition, two fault modes (HPC + fan), NO per-engine fault labels.
- **Source:** PHM Society mirror zip `https://phm-datasets.s3.amazonaws.com/NASA/6.+Turbofan+Engine+Degradation+Simulation+Data+Set.zip` (landing page data.phmsociety.org/nasa/). Do NOT use the data.nasa.gov C-MAPSS page (no downloads).
- Redistribution terms of the dataset and the PDF are UNVERIFIED, so keep raw data out of the GitHub repo and document the download (section 10.2).

### 5.2 Sensor reference (Saxena et al. 2008, Table 2; now written as `data/knowledge_base/authored/sensor_reference.md`)

| ID | Symbol | Description | Unit |
|---|---|---|---|
| s1 | T2 | Fan inlet temperature | degR |
| s2 | T24 | LPC outlet temperature | degR |
| s3 | T30 | HPC outlet temperature | degR |
| s4 | T50 | LPT outlet temperature | degR |
| s5 | P2 | Fan inlet pressure | psia |
| s6 | P15 | Bypass-duct total pressure | psia |
| s7 | P30 | HPC outlet total pressure | psia |
| s8 | Nf | Physical fan speed | rpm |
| s9 | Nc | Physical core speed | rpm |
| s10 | epr | Engine pressure ratio (P50/P2) | - |
| s11 | Ps30 | HPC outlet static pressure | psia |
| s12 | phi | Ratio of fuel flow to Ps30 | pps/psi |
| s13 | NRf | Corrected fan speed | rpm |
| s14 | NRc | Corrected core speed | rpm |
| s15 | BPR | Bypass ratio | - |
| s16 | farB | Burner fuel-air ratio | - |
| s17 | htBleed | Bleed enthalpy | - |
| s18 | Nf_dmd | Demanded fan speed | rpm |
| s19 | PCNfR_dmd | Demanded corrected fan speed | rpm |
| s20 | W31 | HPT coolant bleed | lbm/s |
| s21 | W32 | LPT coolant bleed | lbm/s |

(Units: the original capsule stated them only for s1 (degR), s5 (psia), s8 (rpm), s12 (pps/psi) and s20 (lbm/s). **Update 2026-11-10: every row was checked against Table 2 (page 3) of the PHM08 paper; the verified table, in the authors' own words, is `data/knowledge_base/authored/sensor_reference.md`.** It also records that the files never name the columns: "sensor measurement N" = the N-th row of Table 2 is a convention of all C-MAPSS studies, not stated by the dataset.)

### 5.3 Facts established on 2026-11-10 (all traceable to files)

- **Dataset sizes (counted from the files):** FD001 100 train / 100 test engines; FD002 260 / 259; FD003 100 / 100; FD004 **249 / 248**. The readme says 248 / 249 for FD004 (swapped); the Ramasso-Saxena review and the files agree on 249 / 248.
- **Fault modes:** FD001 and FD002 HPC degradation only; FD003 and FD004 HPC degradation and fan degradation (dataset `readme.txt`, the only source in the corpus that names them). No per-engine labels.
- **Official test RUL:** maximum 145 in both FD001 and FD003; 11 (FD001) and 15 (FD003) test engines have true RUL above the cap of 125.
- **Constant sensors (std < 1e-6 in training):** FD001 s1, s5, s10, s16, s18, s19; FD003 s1, s5, s16, s18, s19 (s10, epr, varies in FD003).
- **Sensor trends towards failure, FD001 training data** (`python -m engineiq.rag.sensor_trends` -> `results/phase8/sensor_trends.csv`; change = mean of the last 10 cycles minus the first 10, median over engines): rising in every engine: T24 (s2), T30 (s3, +14.6 degR), T50 (s4, +24.8 degR), Ps30 (s11), Nf (s8), NRf (s13), BPR (s15), htBleed (s17); falling in every engine: P30 (s7, -2.3 psia), phi (s12), W31 (s20), W32 (s21); mostly rising: Nc (s9, 70% of engines), NRc (s14, 57%); P15 (s6) has almost no trend.
- **FD003 splits into two groups** (`results/phase8/sensor_change_by_engine.csv`): 56 engines follow the FD001 pattern (P30, phi, W31, W32 fall; BPR rises; epr does not rise); 44 engines show the opposite direction on all six of P30, phi, W31, W32, epr and BPR. The split is exact (every engine is in one group on all six sensors); no FD001 engine shows the second pattern. Temperatures (T24, T30, T50), Ps30, Nf, NRf and htBleed rise in all 100 FD003 engines. **Reading the 44 as the fan-degradation mode is an inference, not ground truth** (written into `note_fan_degradation_fd003.md` as such).
- **Simulator facts used by the notes** (C-MAPSS user's guide, PHM08 paper): 90,000 lbf thrust class; 14 inputs (fuel flow + 13 health parameters for fan, LPC, HPC, HPT, LPT); 58 outputs, 21 given to users; health index = minimum of normalized margins (fan, LPC, HPC stall margins with a 15% limit; EGT margin about 2%); failure when it reaches 0; initial wear within 1%; exponential degradation; mixture-distribution process noise plus measurement noise; the controller has a regulator that keeps Ps30 from going too low.


---

## 6. Code layout, configs, service, dashboard, how to run

### 6.1 Code layout on disk (current)

```
engineiq/
  pyproject.toml  check_phase3.py  check_models.py  show_runs.py  check_lgbm_intervals.py
  check_upper_heads.py  check_capped.py  make_structure.py (one-off, deletable)   [throwaway scripts at root]
  configs/base.yaml
  configs/sensor_to_component.yaml            # Phase 7
  data/raw/ (14 files + CHECKSUMS.txt)   data/processed/{subset}_scaler.joblib
  results/phase1 .. phase7 (+ phase7_smoke)  reports/  docs/  notebooks/
  models_store/{FD001,FD003}/{lstm,gru,cnn_lstm,lightgbm}/{42..46}/ (+ _smoke/)
  tests/unit/test_phase3.py (8) test_uncertainty.py (4) test_health.py (4) test_attribution.py (2) test_service.py (3)
  src/engineiq/
    config.py seeding.py logging_utils.py
    data/    schema.py loader.py labeling.py splits.py preprocess.py windows.py prepare.py
    models/  rnn.py cnn_lstm.py factory.py gbm.py
    training/ trainer.py run_experiment.py run_gbm.py run_all.py
    evaluation/ metrics.py accuracy.py plots_accuracy.py uncertainty.py run_uncertainty.py conformal.py health.py
                attribution.py run_attribution.py rollup.py
    service/   __init__.py app.py            # FastAPI
    dashboard/ __init__.py app.py            # Streamlit
    eda/ (empty)   rag/ ngafid/ monitoring/ (not created)
```

**Added 2026-11-10 (all exist now):**

```
  CONTEXT.md RESULTS.md README.md LIMITATIONS.md INSTALL_LOG.md tasks.py requirements.lock .gitignore .env.example
  .github/workflows/ci.yml   prompts/explain_v1.txt   tools/overnight_runner.sh   jobs/ (runner queue and logs; git-ignored)
  docs/{paper/, KB_TAGGING_RULES.md, MODEL_CARD.md, openapi_v0.3.0.json}
  data/knowledge_base/{SOURCES.md, authored/*.md (8), raw/*.pdf|txt, processed/chunks.jsonl, processed/chunks_local.jsonl,
                       index/{embeddings.npy, meta.json}, gold_retrieval.jsonl, relevance_labels.csv}
  src/engineiq/rag/   schema sources ingest chunking tagging build_kb sensor_trends        (Phase 8)
                      embed index retrieve query_builder eval_retrieval example_retrievals (Phase 9)
                      prompts llm validate generate phase10_summary                         (Phase 10)
                      axis3 eval_relevance                                                  (Phase 11)
  src/engineiq/evaluation/{three_axis.py (Phase 12), paper_stats.py, lgbm_quantile_check.py}
  tests/unit/test_rag_phase8.py (23) test_rag_phase9.py (16) test_rag_phase10.py (24) test_rag_phase11.py (5)
             test_phase12.py (2) test_service_explain.py (4)
  results/phase8 phase9 phase10 phase11 phase12 paper
```

Every module with a CLI runs as `python -m engineiq.<package>.<module>`; `python tasks.py --list` shows the pipeline in order.

**Naming trap (caused hours of confusion):** TWO files are named `app.py` (`service/app.py` = FastAPI, `dashboard/app.py` = Streamlit). See Mistakes (section 12) and open decision 7.

### 6.2 Key module facts

- `config.py`: `Settings` (pydantic): seed, training_seeds, paths, data (DataCfg), training/models/uncertainty/health/attribution/evaluation as dicts; `load_settings(path="configs/base.yaml")`. NOTE: `cfg.paths` access differs by code (`cfg.paths.results` works in conformal.py; run_attribution handles both dict and attribute).
- `prepare.py`: `prepare_dataset(subset, cfg, save=True)` returns `Prepared` (features, scaler, train_units, val_units, X_train, y_train, units_train, end_train, X_val, y_val, units_val, end_val, X_test, test_units, y_test_raw (official, primary), y_test_capped). Split uses cfg.seed=42; scaler fit on train engines only. Saves the scaler and `results/phase3/split_manifest_{subset}.json`.
- `factory.py`: `build_model(name, n_features, model_cfg)` expects the WHOLE `models` section and indexes `model_cfg[name]` itself. `NEURAL_MODELS=("lstm","gru","cnn_lstm")`.
- `gbm.py`: `engineer_features(X)` -> (N, 7F) blocks [mean, std, min, max, slope, last, delta]; `quantile_alphas(levels)` -> [0.025, 0.05, 0.1, 0.5, 0.9, 0.95, 0.975]; `fit_lightgbm` -> `{"point": model, "quantiles": {alpha: model}}`. Quantile heads use `boost_from_average=False` (the Phase 6 fix).
- `trainer.py`: targets scaled y/125; Adam; ReduceLROnPlateau (factor 0.5, patience 3); early stop patience 6; grad clip; best-state restore; per-epoch CSV log; collapse detector (val-pred std < 1.0 cycle raises CollapseError). Neural model output * 125 = cycles.
- `metrics.py`: rmse, mae, nasa_score (standard form, d = pred - true; d < 0: exp(-d/13) - 1; d >= 0: exp(d/10) - 1; hand-check true 50 / pred 40 -> 1.158, pred 60 -> 1.718), bucketed_rmse (0-30, 30-100, 100+).
- `uncertainty.py`: `mc_dropout_predict(model, X, rul_cap, passes=50, ...)`; only nn.Dropout layers are put in train mode.
- `run_uncertainty.py`: `interval_metrics(y, lo, hi)` -> picp, mpiw, picp_crit, mpiw_crit (critical = true RUL < 30); gaussian_interval (mean +/- z*std); lgbm_interval (quantile pair).
- `conformal.py`: `conformal_q(lo, hi, y, level)` (widen [lo, hi] by q on each side); 20 random engine splits of validation engines; outputs `per_run_conformal.csv`, `uncertainty_table.csv` (columns: dataset, model, split, level, q_cycles, before_/after_ picp/mpiw/picp_crit/mpiw_crit, after_picp_std). Splits: val_heldout, test_raw, test_capped.
- `health.py`: `classify(rul, healthy_above=100, critical_below=30)` returns "Healthy"/"Warning"/"Critical"; boundaries: 30 -> Warning, 29.999 -> Critical, 100 -> Warning, 100.001 -> Healthy.
- `attribution.py`: `permutation_importance(predict, X, y, repeats, seed)` -> (baseline_rmse, mean_increase[F], std_increase[F]) (same permutations reused across features/models; whole 30-step trace moved between windows); `occlusion(predict, window, train_mean, feature_names, top_k)` -> (original_pred, delta[F], top_k list). delta = occluded - original (NEGATIVE = the feature was pushing RUL UP).
- `run_attribution.py`: CLI `--datasets --models --seeds --repeats --smoke`; helpers `_predictor(cfg, ds, name, seed, n_features)` (loads model.pt; handles full model or state_dict; neural predict multiplies by cap; LightGBM permutes the raw window THEN engineers features), `_kind(feat)` ("operating_setting" if the name starts with "op", else "sensor"), `_stability(...)`. Writes `results/phase7/{permutation_importance.csv, local_examples.csv, stability.csv, stability_flags.json}`.
- `rollup.py`: sums sensor importance per component per (dataset, model, seed), then mean/std over seeds -> `results/phase7/component_importance.csv`.
- **Saved prediction artifacts:** `results/phase5/predictions/{ds}_{model}_{seed}.npz` (val, test) and `truth_{ds}.npz` (y_val, units_val, end_val, y_test_raw, y_test_capped, test_units); `results/phase6/predictions/{ds}_{model}_{seed}.npz` (center_/std_/lo_/hi_ {val, test}[_80/90/95]).

**RAG and Phase 12+ modules (added 2026-11-10; `src/engineiq/rag/` unless noted):**
- `schema.py`: pydantic `Source` and `Chunk` (`extra="forbid"`); chunk fields `chunk_id` (`<doc_id>-NNNN`), `doc_id, title, source_url, license, page, section, doc_type, text, n_tokens, text_sha256, component_tags, sensor_tags, fault_mode_tags, tag_review_status, local_only`; vocabularies for doc types, components, fault modes, sensors.
- `sources.py`: `read_sources(path)` parses the first `| doc_id |` table of `SOURCES.md` (11 columns; `redistribute?` = no -> local-only chunks).
- `ingest.py`: `load_pdf` (pymupdf text blocks; repeated header/footer lines dropped; contents lines dropped; drop-cap join; stops at end matter = references/acknowledgements/author contributions in the last 40% of the document, `is_back_matter_start`); `load_markdown` (front matter stripped; one block per paragraph or table, with its heading); `load_document` picks by suffix (`.pdf`, `.md`, `.txt`).
- `chunking.py`: `approx_tokens` = ceil(1.3 x word/punctuation tokens); `chunk_blocks(blocks, min, max, overlap)`: split on headings and paragraphs, then sentences; 50-token overlap inside a section; tables split by rows with the header repeated.
- `tagging.py`: sensor symbols -> `sN` (longest symbol first), component and fault-mode regexes; rules in `docs/KB_TAGGING_RULES.md`.
- `build_kb.py`: `python -m engineiq.rag.build_kb [--smoke]` -> `processed/chunks.jsonl` (shareable), `processed/chunks_local.jsonl` (local-only), `results/phase8/kb_stats.json`; deterministic (same input, same bytes).
- `sensor_trends.py`: `python -m engineiq.rag.sensor_trends` -> `results/phase8/sensor_trends.csv`, `sensor_change_by_engine.csv`.
- `embed.py`: `SentenceTransformerEmbedder(model, query_prefix)` (lazy import; exact `token_counts`), `HashingEmbedder` (tests and smoke runs only), `make_embedder(rag_cfg, "model" | "hashing")`; outputs are L2-normalised float32.
- `index.py`: `load_chunks(kb_dir, include_local=True)`, `passage_text(chunk)` = title + section + text, `tokenize` (lowercase; letters+digits kept together: `ps30`, `t24`, `s11`, `fd003`; small stop-word list), `BM25Index`, `DenseIndex` (FAISS `IndexFlatIP` or numpy; deterministic tie-break), `resolve_backend("auto")`, `build_dense` / `load_dense` (refuses a stale index: chunk ids and a sha256 of the chunk files must match `index/meta.json`). CLI `python -m engineiq.rag.index [--embedder model|hashing]`.
- `retrieve.py`: `rrf_fuse(rankings, k=60)` (ties: best single rank, then chunk id); `Retriever.retrieve(query | [sub-queries], k=5, mode="rrf"|"bm25"|"dense")` -> `RetrievedChunk(chunk_id, score, dense_rank, bm25_rank, chunk)`; `load_retriever(rag_cfg, embedder_kind="model" | None)` (None = BM25 only).
- `query_builder.py`: `load_sensor_info(sensor_reference.md)`, `PredictionContext(dataset, predicted_rul, health_state, top_sensors)`, `build_queries(ctx, sensors)` -> `Queries(main, sub)`; dataset-level fault context only (`DATASET_FAULTS`); no component tags; operating settings skipped.
- `eval_retrieval.py`: gold relevance as (doc_id, anchor phrase); Recall@1/3/5, MRR (depth 20), nDCG@5; bootstrap CIs; paired RRF-minus-single; `gold_review_pool.csv`. CLI `python -m engineiq.rag.eval_retrieval [--embedder model|hashing|none]`.
- `example_retrievals.py`: the query builder + retriever on the 24 Phase 7 examples -> `results/phase9/example_retrievals.jsonl`.
- `prompts.py`: `load_prompt(path)` -> `Prompt(name, sha256, system, user_template)`; `version` = `explain_v1@<12 hex>`; `render_user(prompt, payload, evidence, sensors)` (never includes the true RUL).
- `llm.py`: `LLMResult`, `LLMError`, `ReplayClient` (keyed by sha256 of system+user), `OllamaClient` (`/api/chat`, JSON mode), `OpenAICompatibleClient` (`/chat/completions`, key from env), `make_client(llm_cfg, provider)` (refuses a real provider while `model` is `TBD`).
- `validate.py`: pydantic `Explanation` / `Finding` (`extra="forbid"`, at most 6 findings and 5 caveats); `validate(text, payload, retrieved, known_ids, sensors)` applies R1-R6 (section 8.7) and tolerates one surrounding code fence.
- `generate.py`: `explain(payload, retriever, client, prompt, sensors, top_k, mode, temperature, max_tokens, failure_log)` -> record (status ok / insufficient_evidence / unavailable; one retry with the errors; disclaimer from code); `save(results_dir, record)`; CLI `python -m engineiq.rag.generate --dataset FD003 --model gru --units 54 [--provider ollama] [--embedder model|none]` (calls the service's `predict()` in-process, so it needs the trained models).
- `phase10_summary.py`: `python -m engineiq.rag.phase10_summary` -> `results/phase10/summary.csv`, `summary.json` (pass rate), `spot_check.csv` (never overwritten once it exists).
- `axis3.py`: `python -m engineiq.rag.axis3 occlusion --models <one model>` -> `results/phase11/occlusion/<model>_seed42.csv`; `python -m engineiq.rag.axis3 retrieve` -> `axis3_per_engine.csv`, `axis3_summary.csv`, `axis3_paired.csv`, `axis3_overlap.csv`, `axis3_run.json`, and `data/knowledge_base/relevance_labels.csv` (only if it does not exist yet).
- `eval_relevance.py`: `python -m engineiq.rag.eval_relevance` -> `results/phase11/relevance_summary.csv` (mean label, share >= 1, share = 2, bootstrap CIs).
- `src/engineiq/evaluation/three_axis.py`: `python -m engineiq.evaluation.three_axis` -> `results/phase12/three_axis.csv`, `axis1_verdicts.csv`, and `RESULTS.md` (the conclusion text is computed from the data).
- `tasks.py` (project root): named tasks, each Python step in its own process (section 6.7).

### 6.3 `configs/base.yaml` (exact, as of 2026-11-10 afternoon)

```yaml
seed: 42
training_seeds: [42, 43, 44, 45, 46]
paths: {raw: data/raw, processed: data/processed, results: results, models: models_store}
data:
  subsets: [FD001, FD003]
  window: 30
  rul_cap: 125
  val_fraction: 0.2
  flat_sensor_std_threshold: 1.0e-6
training:
  epochs: 40
  batch_size: 128
  lr: 1.0e-3
  weight_decay: 1.0e-5
  grad_clip: 1.0
  scheduler: reduce_on_plateau
  collapse_std_threshold: 1.0
models:
  lstm:     {hidden: 64, layers: 2, dropout: 0.2}
  gru:      {hidden: 64, layers: 2, dropout: 0.2}
  cnn_lstm: {channels: 32, kernel: 3, hidden: 64, layers: 1, dropout: 0.2}
  lightgbm: {n_estimators: 500, lr: 0.05, max_depth: 6, early_stopping: 30}
uncertainty:
  mc_passes: 50
  levels: [0.80, 0.90, 0.95]
  quantiles: [0.05, 0.5, 0.95]
health: {healthy_above: 100, critical_below: 30}
attribution: {perm_repeats: 10, top_k: 3}
evaluation: {bootstrap_resamples: 2000, rag_sample_size: 100}
rag:
  kb_dir: data/knowledge_base
  chunk_tokens: {min: 300, max: 450, overlap: 50}
  token_counter: approx   # chunking stays approximate; index build reports exact model token counts
  # Phase 9. bge-small-en-v1.5: MIT license, 512-token input, 384 dims, 33.4M params
  # (model card checked 2026-11-10). The prefix is the card's recommendation for
  # short queries against longer passages; passages get no prefix.
  embedding_model: BAAI/bge-small-en-v1.5
  query_prefix: "Represent this sentence for searching relevant passages: "
  embed_batch_size: 32
  retrieval: {top_k: 5, rrf_k: 60, dense_candidates: 20, bm25_candidates: 20, dense_backend: auto}  # auto = numpy on macOS (FAISS+torch crash), FAISS elsewhere
  gold_file: data/knowledge_base/gold_retrieval.jsonl
  # Phase 10. provider: replay (no network; tests and fallback) | ollama | openai_compatible.
  # The model is chosen in open decision 3; the API key, if any, lives in .env only.
  llm:
    provider: replay          # Phase 10 moves to the Windows GPU laptop (user, 2026-11-10): set provider + model there
    base_url: http://127.0.0.1:11434
    model: TBD
    temperature: 0.0
    max_tokens: 400
    timeout_s: 120
    api_key_env: ENGINEIQ_LLM_KEY
    prompt_file: prompts/explain_v1.txt
    replay_file: results/phase10/replay_responses.json
```

Trainer early-stopping patience (6) is read via `tcfg.get("early_stopping_patience", 6)` (not in the YAML). `rag.llm.provider: replay` and `model: TBD` are deliberate until Phase 10 (START HERE S.3 step 8 sets `provider: ollama` and the model). `rag.retrieval.dense_backend: auto` = numpy on macOS, FAISS elsewhere; set `numpy` to force exact numpy search anywhere.

### 6.4 `configs/sensor_to_component.yaml` (current content; engineering judgment, NOT official; UNREVIEWED)

| Sensor | Component | Confidence |
|---|---|---|
| s2 | LPC | high |
| s3 | HPC | high |
| s4 | LPT | high |
| s6 | Fan | **low** |
| s7 | HPC | high |
| s8 | Fan | high |
| s9 | Core | medium |
| s10 | Engine_level | **low** |
| s11 | HPC | high |
| s12 | Combustor | **low** |
| s13 | Fan | medium |
| s14 | Core | medium |
| s15 | Fan | **low** |
| s17 | Combustor | **low** |
| s20 | Cooling | medium |
| s21 | Cooling | medium |

Each entry has a `why:` line in the YAML. Left unmapped on purpose: s1, s5, s16, s18, s19 (flat in both datasets). s10 is flat in FD001 but varies in FD003. `operating_settings: [op1, op2, op3]` are deliberately outside the map (they are model features and labelled "operating setting" in outputs). Low-confidence lines to review: s6, s10, s12, s15, s17. **s12 matters most** (it drives the FD003 Combustor result). Component vocabulary: Fan, LPC, HPC, Core, LPT, Combustor, Engine_level, Cooling (reuse it for knowledge-base tags, section 8.5).

### 6.5 Service (`src/engineiq/service/app.py`), version 0.3.0

- `GET /v1/health` -> `{"status":"ok"}`; `GET /v1/engines?dataset=FD001|FD003` -> official test unit ids; `POST /v1/predict` body `{dataset, model (default gru), unit_id, seed (default 42)}`.
- **Response:** dataset, model, seed, unit_id, rul_pred, interval_level (0.90), rul_lo, rul_hi, health_state (string), top_sensors [{feature, kind, delta_cycles}] (top 3 by |delta|), official_true_rul, notes[].
- **Interval** = the saved Phase 6 raw 90% interval for that test engine (MC Dropout for neural; quantile heads for LightGBM) widened by `q = conformal_q(...)` computed on ALL validation engines; lo clipped at 0; hi NOT clipped at 125 (official labels reach 145).
- **Display guard (deviation):** `lo, hi = min(lo, pred), max(hi, pred)` so the displayed interval always contains the displayed prediction (needed because LightGBM's point model and quantile heads are separate models; found pred 8.9 vs interval 0-8).
- Test engines only. Seed-42 model by default. Uses `lru_cache` for config, prep, predictors and intervals. Imports `_kind, _predictor` from `run_attribution`.
- `tests/unit/test_service.py`: health; predict gru FD001 unit 34 (0 <= rul_pred <= 126; lo <= pred <= hi; 3 top sensors); unknown engine 404. 3 passed (one harmless Starlette/httpx deprecation warning). UNCONFIRMED: the display-guard edit may not be covered by a dedicated test.
- **`POST /v1/explain` (Phase 14, built 2026-11-10):** request `{dataset, model, unit_id, seed = 42, use_cache = true}`; response = all `/v1/predict` fields + `explanation {status ok|insufficient_evidence|unavailable, summary, findings[{claim, citations}], caveats, citations[{chunk_id, doc_id, title, page, license, source_url}], validator {passed, errors}, llm {provider, model, prompt_version, generated_at, from_cache}}` + `disclaimer`. Order: saved explanation for this exact prediction (within 0.5 cycles, not a failure) -> live generation with `rag.llm` (saved afterwards) -> 503 if no LLM is configured or reachable. 404 for unknown engines. The true RUL never goes to the LLM. Tests: `tests/unit/test_service_explain.py`. Keep the OpenAPI contract stable (export: `docs/openapi_v0.3.0.json`).

### 6.6 Dashboard (`src/engineiq/dashboard/app.py`)

Streamlit; calls the service ONLY (env `ENGINEIQ_API`, default `http://127.0.0.1:8000`). Shows a limitations warning box, three dropdowns (dataset, model, test engine), a Predict button, health state (coloured), predicted RUL, 90% interval, official true RUL, a top-sensors table with a "pushing RUL up/down" column, and an expander with service notes. Warning text: "...the interval is a calibrated 90% band that still under-covers on some test engines; sensor effects come from occlusion on one trained model." If the service is unreachable it shows an error with the uvicorn command. **Since 2026-11-10:** a toggle "Also show the evidence-grounded explanation" calls `/v1/explain` and shows status, validator result, provider/model, from-cache flag, summary, findings with chunk ids, a citations table (chunk, title, page, license), caveats, validator errors and the disclaimer; a 503 is shown as an information message.

### 6.7 How to run (two terminals; in each: `cd` to the project root and activate the venv)

- **Terminal 1:** `uvicorn engineiq.service.app:app --port 8000` (wait for "Uvicorn running on http://127.0.0.1:8000"; the bare URL returns `{"detail":"Not Found"}`, which is NORMAL; the test page is `/docs`).
- **Terminal 2:** `streamlit run src/engineiq/dashboard/app.py --server.port 8600 --server.address 127.0.0.1`, then open http://127.0.0.1:8600.
- **Stop everything:** `Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force`.
- **Port check:** `Get-NetTCPConnection -LocalPort 8000,8600 -State Listen -ErrorAction SilentlyContinue` (prints nothing when the ports are free).
- Restart the service after any change to service code.
- `python -m engineiq.evaluation.run_attribution [--smoke]`, `python -m engineiq.evaluation.rollup`, and `pytest`.
- **Shortcuts (any OS):** `python tasks.py serve` and `python tasks.py dashboard` (in two terminals); macOS stop: Ctrl+C in each.
- **Test counts:** 95 passed on the Mac (2026-11-10, 05:34 IST, job 007). Files: test_phase3 (8), test_uncertainty (4), test_health (4), test_attribution (2), test_service (3), test_service_explain (4), test_rag_phase8 (23), test_rag_phase9 (16), test_rag_phase10 (24), test_rag_phase11 (5), test_phase12 (2). The service, uncertainty and attribution tests need PyTorch and the trained models (`models_store/`); the RAG and Phase 12 tests need neither (they are what CI runs).

---

## 7. Completed work and results (Phases 1-7b)

All numbers below were generated by code and saved under `results/`. Reports for Phases 0-7b were written on the Windows laptop in earlier generations (user-asserted; the Mac folder had only `reports/BLOCKERS.md` when it arrived, so `phase_0.md` ... `phase_7b_*.md` may exist only in the old Windows folder: copy them over in START HERE S.3 step 1 if they are there). `docs/MODEL_CARD.md` and `LIMITATIONS.md` were written on 2026-11-10. Phases 8-16: section 7B.

### 7.1 Phase 3: labels, split, windows

- Flat sensors FD001: s1, s5, s10, s16, s18, s19 (18 features = 3 ops + 15 sensors). FD003: s1, s5, s16, s18, s19 (19 features).
- Window counts (train/val): FD001 14241/3490 (brief: 14207/3524); FD003 17692/4128 (brief: 17522/4298). Totals match the brief (17731, 21820); the difference is due to a different unit shuffle (document it).
- About 30.3% of training and 28.9% of validation windows (FD001) sit exactly at the cap (125).
- Parameter counts (18 features): LSTM 56,897; GRU 43,201; CNN-LSTM 28,961.

### 7.2 Phase 4: models and training (40/40 runs, failed = 0, no collapse; minimum validation-prediction std 38.0 cycles)

Mean +/- std over 5 seeds. Validation = capped labels on the 20 held-out engines. Test = official last windows vs raw RUL.

| Dataset | Model | Val RMSE | Test RMSE |
|---|---|---|---|
| FD001 | cnn_lstm | 12.00 +/- 0.24 | 14.90 +/- 0.31 |
| FD001 | gru | 11.83 +/- 0.07 | 14.83 +/- 0.33 |
| FD001 | lightgbm | 12.44 (deterministic) | 14.18 |
| FD001 | lstm | 12.22 +/- 0.34 | 14.82 +/- 0.22 |
| FD003 | cnn_lstm | 11.18 +/- 0.17 | 14.14 +/- 0.36 |
| FD003 | gru | 11.72 +/- 0.18 | 14.20 +/- 0.18 |
| FD003 | lightgbm | 10.98 | 14.16 |
| FD003 | lstm | 11.95 +/- 0.50 | 14.58 +/- 0.69 |

- Reproducibility verified: same seed -> identical epoch logs; LightGBM `--force` identical.
- **`train_seconds` in the metadata is wall-clock including laptop sleep: NEVER quote it as speed.** Reliable timing: seed-42 batch of 6 jobs 18.9 min; one LSTM about 3.5 min; one LightGBM about 20 s (which CPU: UNCONFIRMED, section 4.2).
- LightGBM was trained via `run_gbm.py` (deviation from the brief's `--model lightgbm`).

### 7.3 Phase 5: accuracy on the official test set (raw RUL; mean over 5 seeds; 95% engine-bootstrap CI)

| Dataset | Model | RMSE [95% CI] | NASA score |
|---|---|---|---|
| FD001 | cnn_lstm | 14.90 [12.54, 17.12] | 392.8 |
| FD001 | gru | 14.83 [12.45, 17.02] | 361.1 |
| FD001 | lightgbm | 14.18 [11.72, 16.60] | 309.6 |
| FD001 | lstm | 14.82 [12.59, 16.91] | 361.2 |
| FD003 | cnn_lstm | 14.14 [11.99, 16.37] | 351.9 |
| FD003 | gru | 14.20 [11.87, 16.49] | 335.9 |
| FD003 | lightgbm | 14.16 [11.91, 16.56] | 372.0 |
| FD003 | lstm | 14.58 [12.45, 16.68] | 347.3 |

- **All 12 paired-bootstrap pairs are NOT distinguishable** (largest gap 0.69 RMSE in FD001, 0.43 in FD003; every difference CI straddles 0). Conclusion: no model is distinguishable on accuracy; name no winner. NASA-score differences were not tested; do not rank on them.
- Error structure (8 figures, plus `results/paper/test_error_by_bucket.csv`): arch-shaped. Seed-averaged mean signed test error is +0.4 to +2.6 cycles below true RUL 30, +6.7 to +10.1 at 50-100 and -18.8 to -21.7 above the cap. The hardest validation engine is the same for all four models (FD001 engine 77, FD003 engine 91; both are VALIDATION engines). On the test set, 7 (FD001) and 5 (FD003) of each model's ten worst engines are shared by all four (`results/paper/worst_engine_overlap.csv`). LightGBM trajectories are jagged versus smooth neural ones; validation residuals are centred within 0.6 cycles of 0 (std 11.0-12.4).
- Paired tests on VALIDATION: 3 of 12 pairs are distinguishable (FD001 GRU better than LSTM; FD003 CNN-LSTM better than LSTM and than GRU); none replicates on the test set (`results/phase5/pairwise_tests.csv`). Capped-label test RMSE: FD001 12.87-13.61, FD003 12.35-12.77 (`results/phase5/accuracy_table.csv`).

### 7.4 Phase 6: uncertainty

- **Raw MC Dropout is badly overconfident:** nominal 90% covers about 62-67% (validation) and about 49-60% (official test). Mid-life (true RUL 30-100) raw coverage of the neural models is 0.34-0.42 over all seeds (the earlier "LSTM 0.32, width about 12" was one seed; `results/paper/raw_coverage_by_bucket.csv`).
- **LightGBM upper-quantile bug (FIXED):** the upper heads (0.9, 0.95, 0.975) had best_iteration = 1 and predicted exactly 125.0 everywhere, because about 30% of labels equal the cap so the start value was 125. **All pre-fix LightGBM interval numbers are INVALID** (including an earlier wrong "roughly calibrated" verdict). Variants tried on FD001 seed 42: A = start at 0 (`boost_from_average=False`; val pinball alpha 0.9: 2.11, alpha 0.95: 1.43; best); B = init from point predictions (worse, overfit after about 100 trees); C = point + validation-residual quantile (no trees). A was chosen on validation pinball only. All 10 (dataset, seed) LightGBM runs were retrained; post-fix upper-head best_iteration is about 145-190. Post-fix raw 90% validation coverage over all validation windows: 0.567 (FD001), 0.537 (FD003) (0.530 on the held-out half); mid-life 0.77-0.80, plateau (true RUL >= 100) 0.31-0.35. Reproduced from saved models by `python -m engineiq.evaluation.lgbm_quantile_check` (`results/paper/lgbm_quantile_check.csv`): default start = best_iteration 1, a single prediction of 125.0; validation pinball A 2.11 / 1.42 vs B 2.51 / 1.87 (alpha 0.9 / 0.95); C's 2.10 / 1.27 is in-sample (fitted on validation).
- **Conformal calibration** (fit on half the validation engines; evaluated on the other half and on the official test; before and after both kept; applied identically to all models):
  - Held-out validation 90% coverage after calibration: 0.882-0.903 (all 8 combinations).
  - Official-test 90% coverage after (raw labels): neural FD001 0.852-0.863, FD003 0.829-0.851; LightGBM FD001 0.803, FD003 0.765.
  - Widths after at 90%: neural about 41-46; LightGBM about 34-37.
  - Near end of life (true RUL < 30; 25 FD001 and 20 FD003 test engines), after, on the test set: neural 28.1-33.3 wide (FD001) and 54.2-55.6 (FD003) with 0.98-1.00 coverage; LightGBM 18.2 (FD001) and 15.3 (FD003) wide with 0.924 and 0.945 coverage. Binomial standard error of a test coverage near 0.85 with 100 engines: about 0.036.
  - Engine-weighted held-out validation coverage (each engine counted equally, like test engines): 0.869-0.896 (`results/paper/val_coverage_engine_weighted.csv`).
- **Cap explanation (`check_capped.py`; post-hoc check on test labels, used only to explain, not to tune):** 11/100 FD001 and 15/100 FD003 test engines have true RUL > 125. After-conformal 90% coverage, capped vs raw labels: FD001 cnn_lstm 0.890/0.863, gru 0.881/0.852, lightgbm 0.892/0.803, lstm 0.892/0.863; FD003 cnn_lstm 0.878/0.829, gru 0.896/0.851, lightgbm 0.880/0.765, lstm 0.880/0.840. Conclusion: the test shortfall is largely a label-ceiling artifact, strongest for LightGBM, whose widened upper bounds never exceed 134.1 (FD001) and 131.0 (FD003) cycles and cover only 0.12 and 0.03 of the above-cap engines, against 0.57-0.73 for the neural models (`results/paper/test_coverage_above_cap.csv`, `test_upper_bounds.csv`); LightGBM's validation/test rank flip is explained by the cap. Report both; raw is primary.

### 7.5 Phase 7: attribution and health states

- Permutation importance was measured on VALIDATION windows against capped labels (caveat: models were early-stopped on those engines; the official test has only 100 windows, too noisy). 40 runs; baselines reproduce Phase 4 (GRU FD001 seed 42: 11.82).
- **Global:** s11, s9, s12, s7 dominate; every NEURAL model has at least 3 of these 4 in its top 5 in both datasets; LightGBM has 2 of them in FD001 and 3 in FD003 (seed-mean importances). No operating setting appears in any top 5. FD003 importances are larger than FD001 (interpretation untested: two fault modes). LightGBM ranks s3 2nd (FD001) / 4th (FD003) (no neural model has s3 in its top 5); in FD003 LightGBM s11 = 8.5 vs 3.4-4.0 for neural models (likely an effect of engineered features).
- **Stability** (`results/phase7/stability.csv`, `stability_flags.json`; no [FLAG], so no identical rankings): cross-model Kendall tau GRU-LSTM 0.90 (FD001) / 0.80 (FD003); LightGBM vs neural 0.46-0.56 (FD001), 0.56-0.71 (FD003). Across seeds (tau / top-5 overlap): LSTM least stable (FD001 0.652/0.70; FD003 0.743/0.74); GRU 0.822/0.72 and 0.813/0.92; CNN-LSTM 0.807/0.82 and 0.869/0.92. LightGBM's 1.0 is meaningless (deterministic).
- **Component roll-up** (`results/phase7/component_importance.csv`): HPC is among the top three components in every combination and leads in 6 of 8. FD001 order is consistently HPC > Core/Fan > Combustor > Cooling/LPT/LPC. FD003 neural Combustor 6.7-8.1 (FD001: 2.2-3.0), LightGBM 4.9; FD003 GRU and LSTM have Combustor about equal to HPC. Operating settings are about 0. The initial "unmapped" FD003 importance (0.7-0.9) came from s6 and s10 (trending in FD003); they were mapped (low confidence). **Do NOT read the Combustor result as "fuel-side degradation" until s12 is reviewed.**
- **Local examples** (GRU FD001, seed 42): engine 34 true RUL 7 / pred 7.2 (top s11 +9.32, s8 +5.72, s13 +5.49); engine 43 true 59 / pred 61.7; engine 25 true 145 / pred 111.7 (cap effect; top s20 -7.3).
- Pytest: 18 passed after Phase 7 (before the service tests were added); with the 3 service tests the expected total is 21.

### 7.6 Phase 7b: minimal service + dashboard (manual check on FD001 engine 34, true RUL 7)

- gru: predicted 7.2, Critical; interval first 0-28 (old constant-width band), then 0-26 with the Phase 6 conformal interval (not much narrower; the narrow bands belong to LightGBM near end of life; an earlier "much narrower" expectation was wrong).
- lightgbm: predicted 8.9, Critical; interval 0-8 before the display guard (a bug), 0-9 after.
- The top-sensor table rows (s11, s8, s13) were confirmed visible by the user.

### 7.7 Demo-relevant engines (useful for a presentation; all from the results above)

| Engine | Why it is interesting |
|---|---|
| FD001 engine 34 (true RUL 7) | Clean Critical case; prediction 7.2; top sensors s11, s8, s13 |
| FD001 engine 43 (true RUL 59) | Warning-range case; prediction 61.7 |
| FD001 engine 25 (true RUL 145) | Cap effect: prediction 111.7 because the cap is 125; shows the label-ceiling limitation honestly |
| FD003 engine 54 (test; true RUL 87) | All four models over-predict it by about 34 cycles on average; good "honest limitation" example (`results/paper/worst_test_engines.csv`). Engine 91, listed here before, is a validation engine and cannot be chosen in the dashboard |
| FD003 engine 83 (test; true RUL 145) | All four models under-predict it by about 31 cycles: the cap effect |

---

## 7B. Completed work and results (Phases 8-16, all on 2026-11-10)

Every number below comes from a file under `results/` or the project tree; reports with exact commands: `reports/phase_8.md`, `phase_9.md`, `phase_10.md`, `phase_11.md`, `phase_12.md`, `phase_14_15.md`.

### 7B.1 Phase 8: knowledge base (DONE; human reviews PENDING)

- **Corpus (`data/knowledge_base/SOURCES.md`, `results/phase8/kb_stats.json`): 13 documents, 162 chunks (135 shareable, 27 local-only).** Chunk length (approximate tokens) min 43 / median 392 / max 450; 0 above 450; 24 below 300 (ends of documents and sections). Tag coverage: component 72, sensor 28, fault mode 10 chunks.

| doc_id | What | License / terms (exact text in SOURCES.md) | Chunks |
|---|---|---|---|
| `phm08_damage_propagation` | Saxena, Goebel, Simon, Eklund, PHM08 damage-propagation paper (from the dataset zip) | none found; **local use only** (S16) | 25 |
| `cmapss_readme` | the dataset's `readme.txt` (UTF-8 copy, one typo fixed) | none found; **local use only** (S26) | 2 |
| `cmapss_users_guide_2007` | Frederick, DeCastro, Litt, C-MAPSS user's guide, NASA/TM-2007-215026 (NTRS) | NTRS: "Public Use Permitted" | 59 |
| `ramasso_saxena_cmapss_review_2014` | Ramasso, Saxena, review of approaches on C-MAPSS (NTRS) | CC BY 3.0 US (stated in the PDF) | 28 |
| `arias_chao_ncmapss_2021` | Arias Chao, Kulkarni, Goebel, Fink, N-CMAPSS data descriptor, Data 2021, 6, 5 (MDPI) | CC BY 4.0 | 26 |
| `sensor_reference` | authored: s1-s21 symbols, descriptions, units, verified against PHM08 Table 2 | project-authored | 4 |
| `engineiq_project_note` | authored: how to read EngineIQ outputs (cap, health states, interval, occlusion sign) | project-authored | 2 |
| `note_cmapss_engine_layout` | synthesized note: simulated engine, modules, station labels | project-authored | 2 |
| `note_hpc_degradation_signals` | synthesized note: HPC degradation + measured FD001 sensor trends | project-authored | 3 |
| `note_fan_degradation_fd003` | synthesized note: fan degradation and the 56/44 FD003 split (inference flagged) | project-authored | 3 |
| `note_fd001_fd003_datasets` | synthesized note: what the subsets contain and what is not known | project-authored | 3 |
| `note_prognostics_scoring` | synthesized note: asymmetric score, comparing results across papers | project-authored | 2 |
| `note_simulation_limits` | synthesized note: gaps between C-MAPSS and real engines; N-CMAPSS | project-authored | 3 |

- Synthesized notes: own words, `derived_from` front matter, the line "Synthesized note, not an official manual; based on a simulation dataset", every claim either cited to a doc_id or marked "General engineering background (not from the cited sources)". Checked by Claude against the sources; **human review PENDING**.
- The PDFs' reference lists, acknowledgements and author contributions are dropped at ingest (26 noise chunks removed).
- `SOURCES.md` has no excluded candidates and no candidates waiting for download (the user downloaded the three NTRS/MDPI papers by curl and browser; Claude's shell cannot reach those sites). Growing the corpus (S19 asked for 20-40 documents) means finding more openly licensed sources, checking each license on its landing page, adding a row, then `python tasks.py kb retrieval`.
- Tests: `tests/unit/test_rag_phase8.py`, 23 passed.

### 7B.2 Phase 9: retrieval (DONE; gold set unverified)

- Embedding model BAAI/bge-small-en-v1.5 (MIT, 512 tokens, 384 dims); built on the Mac: 162 chunks, exact model tokens max 494 / median 365, **0 truncated** (`data/knowledge_base/index/meta.json`). Dense search exact (numpy on macOS). BM25 with a sensor-symbol tokenizer. RRF k = 60 over 20 + 20 candidates, top 5. Queries from a prediction = one main query + one sub-query per top sensor, all fused.
- Gold set `data/knowledge_base/gold_retrieval.jsonl`: 20 draft questions written like an engineer would ask, relevance stored as (doc_id, anchor phrase); `verified_by_human: false` for all.
- **Results (Mac, `results/phase9/retrieval_metrics.csv`, `retrieval_paired.csv`):**

| Metric | BM25 | Dense | RRF |
|---|---|---|---|
| Recall@1 | 0.337 | 0.325 | 0.375 |
| Recall@3 | 0.562 | 0.525 | 0.579 |
| Recall@5 | 0.671 | 0.592 | 0.671 |
| MRR | 0.696 | 0.626 | 0.698 |
| nDCG@5 | 0.598 | 0.532 | 0.608 |

  No paired 95% CI (RRF minus BM25, RRF minus dense) excludes zero; RRF is never worse than the better single retriever; do not claim RRF wins. The draft labels are incomplete (lower bounds); `results/phase9/gold_review_pool.csv` lists every unlabelled top-5 chunk for the human to judge (pooling).
- Example retrievals for the 24 Phase 7 examples: `results/phase9/example_retrievals.jsonl` (RRF). Known weakness: FD003 examples rarely retrieve the fan note (1 of 60 FD003 hits under BM25).
- Tests: `tests/unit/test_rag_phase9.py`, 16 passed (FAISS checked in a separate process).

### 7B.3 Phase 10: explanation generation and validator (CODE DONE; no LLM run)

- `prompts/explain_v1.txt` (version id `explain_v1@<first 12 hex of its sha256>`), clients (Ollama, OpenAI-compatible, replay), validator R1-R6, disclaimer from code (R7), one retry with the errors, failure log, saved JSON per engine, `phase10_summary` (pass rate, spot-check sheet).
- Tests: `tests/unit/test_rag_phase10.py`, 24 passed (HTTP clients tested with a mock transport; no network).
- **Not done:** any run with a real model (START HERE S.3 on Windows); the spot-check.

### 7B.4 Phase 11: Axis 3 (DONE except human labels)

- Occlusion top 3 for all 4 models x 200 official test engines (seed 42), one model per process (`results/phase11/occlusion/*.csv`, 600 rows per model). Cross-machine check against the Windows Phase 7 examples (24 engine-model pairs): the three neural models and LightGBM FD001 reproduce the predictions exactly; **LightGBM FD003 differs by 0.2-1.4 cycles** on all three example engines (59.32 -> 60.21, 118.54 -> 118.70, 6.71 -> 8.07; the Mac and Claude's Linux workspace agree with each other), and for engine 37 two near-tied sensors swap order. Likely floating-point differences in the engineered features near a tree split. Saved Phase 5-6 results are unaffected (they were computed once on Windows); live predictions of LightGBM FD003 depend on the machine.
- **Results (`results/phase11/axis3_summary.csv`, `axis3_overlap.csv`, `axis3_paired.csv`):** sensor_hit@5 0.938-0.968 for every model and dataset; tag_precision 0.968-0.998 (circular, saturated; secondary only); share of authored evidence 0.67-0.72; evidence overlap (Jaccard of top-5 sets on the same engine) neural-neural 0.68-0.80, LightGBM-neural 0.63-0.66; 8 of 36 paired CIs exclude zero, all differences at most 0.03 (no multiple-comparison correction).
- **Reading:** the automatic metrics cannot separate the models; they differ in WHICH evidence they retrieve (LightGBM most). The primary evidence will be the human labels in `data/knowledge_base/relevance_labels.csv` (40 pairs, 5 per dataset x model, rubric 0/1/2); `python -m engineiq.rag.eval_relevance` scores them.
- Tests: `tests/unit/test_rag_phase11.py`, 5 passed.

### 7B.5 Phase 12: three-axis comparison (DONE, provisional on Axis 3)

- `python -m engineiq.evaluation.three_axis` -> `results/phase12/three_axis.csv`, `axis1_verdicts.csv`, `RESULTS.md` (generated; the conclusion text is computed from the data and refuses to name a winner while accuracy is tied).
- Findings: accuracy 0 of 24 test-set pairs distinguishable (3 of 12 validation pairs are); uncertainty after widening: validation coverage within 0.018 of 0.90 for every model, capped-label test coverage higher than raw for every model, LightGBM narrowest (37.0 / 34.2 cycles) with the lowest raw-test coverage (0.803 / 0.765); Axis 3 as in 7B.4; LightGBM deterministic across seeds. **No winner named.**
- Tests: `tests/unit/test_phase12.py`, 2 passed.

### 7B.6 Phases 14-15: `/v1/explain` and the dashboard panel

- Service 0.3.0: `POST /v1/explain` (section 6.5), cache-first, 503 without a cached explanation or a configured LLM, 404 for unknown engines; typed pydantic responses; OpenAPI exported to `docs/openapi_v0.3.0.json`. Tests: `tests/unit/test_service_explain.py` 4 + `test_service.py` 3, all pass on the Mac.
- Dashboard: explanation toggle and panel (section 6.6). **Nobody has looked at it yet** (BLOCKERS).

### 7B.7 Phase 16 (PARTIAL)

- Done: `tasks.py` (task runner), `README.md`, `LIMITATIONS.md` (16 items), `docs/MODEL_CARD.md`, `.github/workflows/ci.yml` (runs the RAG and Phase 12 tests and ruff on new code with Python 3.13 and CPU PyTorch; never run because there is no GitHub repo), `docs/openapi_v0.3.0.json`, `requirements.lock`, `INSTALL_LOG.md`.
- Measured (job 008): coverage 54% of `src/`; mypy 46 findings in older + new code (the 8 in new code fixed in the afternoon); ruff 27 findings, all in older code.
- Not done: Docker / docker-compose, GitHub, the 80% coverage target, cleaning older lint/type findings, an end-to-end `python tasks.py reproduce` run, renaming the two `app.py` files, removing the throwaway root scripts.

### 7B.8 Phase 13: NGAFID (NOT STARTED)

Separate anomaly module; needs the user to register and download the data into `data/ngafid/`. Nothing built.

---

## 8. RAG pipeline: design for Phases 8-11 (built; results in 7B, differences in 8.10)

**Status 2026-11-10: this section is the DESIGN as agreed before building; almost all of it is now built.** What exists and what was measured is in section 7B; the differences between plan and build are in 8.10. Items below still marked PROPOSED were built as described unless 8.10 says otherwise.

**Provenance warning.** The original capsule was TRUNCATED mid-sentence inside the Phase 8 spec ("...unit test a"). Only the high-level content of Phases 8-16 survived. Everything in this section is either (i) taken from the surviving brief text, or (ii) a design PROPOSED by Claude in the session of 2026-10-23 and NOT yet agreed in detail. Items are marked accordingly. If exact acceptance criteria matter, ask the user for the full AGENT_BRIEF text.

### 8.0 Overview

RAG here means: the LLM is GIVEN knowledge at question time (retrieved text chunks pasted into its prompt) instead of having it trained in. **Nothing is trained in the RAG pipeline** (S7). The only potentially heavy step is the LLM writing the answer.

```
BUILD TIME (once; offline after the first model download)
  Phase 8   sources -> parse -> clean -> chunk -> tag -> chunks.jsonl   (+ SOURCES.md)
  Phase 9   chunks -> embeddings -> FAISS index ; chunks -> BM25 index ; RRF retriever
QUERY TIME (every "Explain" click / API call)
  1  dashboard -> API  POST /v1/explain {dataset, model, unit_id, seed}
  2  RUL model -> prediction, interval, health state              existing code, under 1 s, light
  3  occlusion -> top-3 sensors with direction                    existing code, under 1 s, light
  4  query builder -> text query (+ optional per-sensor sub-queries)    new, instant
  5  embed the query -> FAISS top-N + BM25 top-N -> RRF (k=60) -> top-k chunks   new, ~0.1 s + milliseconds
  6  prompt builder: prediction facts + k chunks + rules          new, instant
  7  LLM writes a structured explanation with chunk-id citations  THE ONLY HEAVY STEP
  8  validator: schema, cited ids exist, cited ids were retrieved, numbers match   new, instant
  9  API returns prediction + validated explanation + citations; dashboard renders; result saved under results/
```

Phase map: 8 = knowledge base; 9 = retrieval; 10 = explanation generation + validator; 11 = RAG evaluation (feeds Axis 3 of Phase 12).

### 8.1 Scale: the brief versus "RAG-lite" (status: RAG-lite size in effect, S21; the user asked for the brief's scale in S19, so growing the corpus remains open)

| Item | Brief (LOCKED) | RAG-lite (PROPOSED) |
|---|---|---|
| Documents | 20-40 | 8-12 |
| Chunks | ESTIMATE: a few hundred | about 100-200 |
| Retrieval | FAISS + BM25 + RRF (k=60) | same |
| Retrieval gold labels | about 40 | 15-20 |
| Relevance labels (0/1/2) | about 100 | 30-40 |
| Explanation spot-checks | 30 | 10-15 |
| SOURCES.md, validator, all Hard Rules | full | unchanged (integrity rules never loosen) |

- RAG-lite saves the USER'S time (sourcing, license checks, labelling), not compute: the pipeline is already cheap.
- Costs of going small: weaker statistics on Axis 3 (wide CIs; likely "no clear difference"), less topic coverage (some engines will retrieve weak chunks, so the explanation must be able to say "insufficient evidence"), and a bigger caveat for publication (reviewers will want the larger version; frame RAG-lite as a working pilot).
- Build everything config-driven so scaling up later means adding documents and labels, not rewriting code. Record the choice as a documented deviation in `docs/MODEL_CARD.md` and `LIMITATIONS.md`.
- **Default until the user decides:** start at RAG-lite scale, say so in one line, proceed.

### 8.2 Phase 8a: sources policy, candidates, `SOURCES.md`

**Policy (Hard Rule 2):**
- Only documents actually fetched or user-provided. Every document gets a row in `data/knowledge_base/SOURCES.md`.
- Unclear license = EXCLUDE and list it in the exclusion table with the reason.
- Real maintenance manuals (AMM etc.) are proprietary and unusable. There is no ready-made authoritative open turbofan-maintenance corpus, so the knowledge base will be open papers + NASA material + clearly labelled synthesized notes: small and honest, not big and impressive.
- Verify each candidate yourself from its landing page: record the exact license or terms text, URL and the date retrieved. Never rely on memory for a license.

**Candidate sources (status as of 2026-10-23: nothing license-verified; outcome on 2026-11-10: see the corpus table in 7B.1):**

| Candidate | Type | Status |
|---|---|---|
| Saxena, Goebel, Simon, Eklund, PHM08 paper on damage propagation modeling for aircraft engine run-to-failure simulation | paper | The user HAS the PDF (`data/raw/Damage Propagation Modeling.pdf`, from the dataset zip). Existence confirmed; license/redistribution UNVERIFIED |
| C-MAPSS dataset `readme.txt` (in `data/raw`) | dataset readme | Exists; terms UNVERIFIED |
| NASA/NTRS technical reports on C-MAPSS and engine health management (e.g. the C-MAPSS user's guide) | NASA report | UNVERIFIED: confirm exact title, number, URL and license on NTRS before inclusion |
| Open-access turbofan RUL or RAG-for-aircraft-troubleshooting papers | papers | UNVERIFIED: include only if CC-BY / CC0 / public domain (or equivalent) is verified |
| NASA educational turbofan material | educational | UNVERIFIED |
| `sensor_reference.md` | authored | To be written from Saxena et al. Table 2 (section 5.2); facts cited, own words |
| Synthesized notes and a project note | authored | To be written in Claude's own words (section 8.3) |

**Open judgment call about the PHM08 PDF (RESOLVED 2026-11-10: option B, local use only, S16; the dataset readme followed the same option, S26):** the paper reached the user inside the NASA dataset zip but was published through a conference, so redistribution rights are unclear. Per Hard Rule 2 the default is EXCLUDE it from anything committed to GitHub. Options: (A) exclude it and rely on the NASA/open sources plus authored notes; (B) the user explicitly decides to use it LOCALLY only (`redistribute: no`, `local_use_only: yes`, stated openly in SOURCES.md, PDF and its chunks git-ignored); (C) seek permission. Do not silently pick B.

**`SOURCES.md` template (PROPOSED):**

```markdown
# SOURCES.md
| doc_id | title | authors | URL | license (exact text) | date retrieved | local path | doc_type | redistribute? | included? | notes |
|---|---|---|---|---|---|---|---|---|---|---|

## Excluded candidates
| title | URL | reason (e.g. license unclear / not retrievable / proprietary) | date checked |
|---|---|---|---|
```

`doc_type` values: `paper`, `nasa_report`, `educational`, `dataset_readme`, `sensor_reference`, `synthesized_note`, `project_note`.

### 8.3 Phase 8b: authored documents

- **`sensor_reference.md`** (`doc_type: sensor_reference`): one entry per sensor s1-s21 (ID, symbol, description, unit, station) in the author's own words, citing Saxena et al. Verify every row against the PDF first (section 5.2 caveat).
- **Synthesized notes** (`doc_type: synthesized_note`), 4-6 for RAG-lite, about 10 for the full corpus. Rules: own words; each note's front matter lists `derived_from: [doc_ids]`; never claims to be an official manual; NEVER contains invented section numbers, part numbers, FAA/EASA references or procedures; each carries the line "synthesized note, not an official manual; based on a simulation dataset"; every statement not supported by a listed source is marked as general engineering background; the user reviews all notes.
- **Proposed topics** (PROPOSED): (1) turbofan layout and the C-MAPSS station labels (fan, LPC, HPC, combustor, HPT, LPT); (2) what HPC degradation looks like in the signals (T30, P30, Ps30, phi, Nc, NRc) and what a rising or falling HPC outlet temperature / HPC static pressure / fan speed typically indicates; (3) fan degradation and the signals it affects (Nf, NRf, BPR, P15); (4) what the simulated fault modes in FD001 and FD003 are, and what is NOT known (no per-engine fault labels in FD003); (5) how to read the model outputs (sign convention of the occlusion delta, interval, health state); (6) limits of a simulation dataset.
- **Project note** (`doc_type: project_note`): EngineIQ's own definitions, fully traceable to configs: health thresholds (Healthy > 100, Warning 30-100, Critical < 30), the RUL cap of 125 and why predictions cannot exceed it, MC Dropout vs quantile intervals plus conformal widening, the occlusion sign convention (negative delta = the sensor was pushing RUL up). Safe and useful for retrieval ("what does Critical mean here?").

### 8.4 Phase 8c: parsing and chunking

- **Parsing:** pymupdf for PDFs (Python 3.13 wheel availability UNVERIFIED); Markdown/text pass through. Clean repeated headers/footers and page numbers; fix hyphenation and ligatures; keep the page number for every chunk. Tables parse poorly from PDFs, which is why the sensor table is authored as `sensor_reference.md` instead of parsed.
- **Chunking:** 300-450 tokens with 50 overlap. Split on headings and paragraphs first, then on sentences to fit the window. Never cross a document boundary.
- **Token counting (PROPOSED):** count with the embedding model's own tokenizer, and pick an embedding model whose maximum input length is at least the maximum chunk size. Catch: `all-MiniLM-L6-v2` truncates input at about 256 word pieces (verify on its model card), so 300-450-token chunks would be silently cut; `bge-small-en-v1.5` accepts 512 (verify). Otherwise shrink the chunk window and record the deviation.
- **Deterministic output:** `chunk_id = {doc_id}-{ordinal:04d}`, stable across rebuilds on the same input; NO timestamps inside `chunks.jsonl` (retrieval dates live in `SOURCES.md`). Output: `data/knowledge_base/processed/chunks.jsonl`, one JSON object per line.

### 8.5 Phase 8d: chunk schema, tags, acceptance, tests

**Chunk fields (from the brief):** `chunk_id, doc_id, title, source_url, license, page, section, doc_type, component_tags, sensor_tags, fault_mode_tags`. **Proposed extras:** `text, n_tokens, text_sha256, tag_review_status ("auto" | "reviewed")`. Validate with a pydantic model in `rag/schema.py`.

Illustrative record (placeholder values, not real data):

```json
{"chunk_id":"<doc_id>-0007","doc_id":"<doc_id>","title":"<title>","source_url":"<url>","license":"<license>","page":4,"section":"<section or null>","doc_type":"paper","text":"<chunk text>","n_tokens":372,"component_tags":["HPC"],"sensor_tags":["s11"],"fault_mode_tags":["HPC_degradation"],"tag_review_status":"auto","text_sha256":"<hash>"}
```

**Tagging:** rule-based and documented in `docs/KB_TAGGING_RULES.md`, then reviewed by the user (BLOCKED_ON_HUMAN).
- `component_tags` use the SAME vocabulary as `configs/sensor_to_component.yaml`: Fan, LPC, HPC, Core, LPT, Combustor, Engine_level, Cooling.
- `sensor_tags`: match sensor symbols (T24, T30, T50, P15, P30, Ps30, Nf, Nc, epr, phi, NRf, NRc, BPR, farB, htBleed, Nf_dmd, PCNfR_dmd, W31, W32) and `sN` ids in the chunk text.
- `fault_mode_tags`: `HPC_degradation`, `fan_degradation`, matched from the text; never imply per-engine ground truth.

**Acceptance (reconstructed; the spec was cut off):** `SOURCES.md` complete (every included document has title, URL, license, date); `chunks.jsonl` validates against the schema; no chunk lacks `doc_id`/source; counts printed (documents, chunks, token-length distribution, tag coverage); unit tests pass; `reports/phase_8.md` written (built, exact commands, PASS/FAIL, key numbers with paths, deviations, open issues); `reports/BLOCKERS.md` updated (chunk-tag review).

**Unit tests (PROPOSED):** schema accepts good and rejects bad records; chunk length within bounds; overlap correct; `chunk_id` unique and stable; tag rules on toy text; no chunk without `doc_id`; build is deterministic (same input -> identical file hash).

**Commands (PROPOSED):** `python -m engineiq.rag.build_kb [--smoke]`.

### 8.6 Phase 9: retrieval, query builder, gold set

- **Embedding model (DONE 2026-11-10: `BAAI/bge-small-en-v1.5`, MIT confirmed on the model card, S25):** candidates were `BAAI/bge-small-en-v1.5` (512-token input) and `sentence-transformers/all-MiniLM-L6-v2` (256-token truncation, see 8.4). Record the choice in the config and `docs/MODEL_CARD.md`.
- **Dense index:** normalised embeddings in an exact FAISS inner-product index (`IndexFlatIP` = cosine). With about 100-600 chunks approximate search is pointless. If `faiss-cpu` will not install on Python 3.13, fall back to exact numpy search and document the deviation (FAISS is a locked decision).
- **Sparse index:** BM25 (`rank_bm25`), tokenizer that keeps sensor symbols such as `Ps30`, `T24` and ids like `s11` as single tokens.
- **Fusion:** Reciprocal Rank Fusion, `score(d) = sum over retrievers of 1/(k + rank)`, ranks start at 1, k = 60. Take the top-N (about 20) from each retriever, fuse, return the top-k (about 5).
- **Interface (PROPOSED):** `retrieve(query, k) -> list[RetrievedChunk(chunk_id, rrf_score, dense_rank, bm25_rank)]`. Indexes persist under `data/knowledge_base/index/` (derived files; git-ignored; rebuilt by script).
- **Query builder (PROPOSED).** Input: dataset, health state, predicted RUL, top sensors (name, direction). Output: one query text plus optional per-sensor sub-queries fused by RRF. Illustrative shape: "Turbofan engine in Critical condition. Largest contributing signals: HPC outlet static pressure (Ps30), physical fan speed (Nf), corrected fan speed (NRf). Fault context: HPC degradation." Build sensor phrases from the SENSOR REFERENCE (symbol + description), not from component tags.
- **Circularity caution (limitation h):** if the sensor-to-component map steers the queries AND the same map/tags score relevance, the Axis 3 automatic proxy is circular. Keep component names out of the queries, treat the tag-based proxy as secondary, and make the human relevance labels (Phase 11) the primary evidence.
- **Gold set (draft of 20 written 2026-11-10, relevance as (doc_id, anchor) not chunk ids; human verification BLOCKED_ON_HUMAN):** about 40 (query, relevant chunk ids) pairs (15-20 for RAG-lite) in `data/knowledge_base/gold_retrieval.jsonl`. Claude drafts, the user verifies. Write queries the way an engineer would phrase an engine situation, not by copying chunk wording (copying inflates lexical retrieval scores).
- **Metrics and ablation:** Recall@1/3/5, MRR, nDCG@5 for dense-only, BM25-only and RRF, with bootstrap CIs over queries; with so few queries expect wide CIs and do not claim RRF "wins" unless the CIs support it. Outputs in `results/phase9/`.
- **Tests (PROPOSED):** RRF on toy rankings; top-k shape and ordering; query-builder determinism; sensor-symbol tokenization; index round-trip. No network in tests.

### 8.7 Phase 10: explanation generation and validator

- **LLM interface (PROPOSED), provider-agnostic:** `LLMClient.generate(system, user, max_tokens, temperature) -> LLMResult(text, model, provider, latency_s, tokens)`. Implementations: `OllamaClient` (local HTTP, default `http://127.0.0.1:11434`), `OpenAICompatibleClient` (base URL + API key from env var; covers many hosted APIs and vLLM-style college GPU servers), `ReplayClient` (returns saved explanations; used for tests and the presentation fallback). Switching provider = a config change. The API key comes from `.env` and is never committed.
- **Prompt rules (PROPOSED), stored as a versioned file `prompts/explain_v1.txt`:** use ONLY the numbered evidence chunks; cite chunk ids after each claim; if the chunks do not support a claim, do not make it and set `insufficient_evidence = true`; never invent section numbers, manual references, part numbers or procedures; state that the data is simulated and not for maintenance decisions; output JSON in the schema below. Temperature 0.
- **Output schema (PROPOSED):**

```json
{"summary": "1-2 sentences using only the supplied prediction facts",
 "findings": [{"claim": "...", "citations": ["<chunk_id>"]}],
 "insufficient_evidence": false,
 "caveats": ["..."]}
```

- **Validator.** From the brief (LOCKED): every citation must exist and must have been retrieved. Proposed additions marked (+):
  - R1 output parses and matches the schema.
  - R2 every cited chunk id exists in `chunks.jsonl`.
  - R3 every cited chunk id was among the chunks retrieved for THIS request.
  - R4 (+) every finding has at least one citation unless `insufficient_evidence` is true.
  - R5 (+) numbers stated about the engine (RUL, interval bounds, health state, top sensors) match the prediction payload.
  - R6 (+) no manual-style reference (such as "AMM", "ATA chapter", "FAA", "EASA", AD numbers) unless that exact string occurs in a retrieved chunk.
  - R7 (+) the simulated-data disclaimer is present (better: appended by the service, not left to the LLM).
- **Limit of the validator (limitation 6):** it proves sources exist and were retrieved, NOT that the reasoning is correct.
- **Failure policy (PROPOSED):** one regeneration attempt; if it still fails, return the prediction with `explanation.status = "unavailable"` and the validator errors, log to `results/phase10/failures.jsonl`, and never show an unvalidated explanation.
- **Reproducibility (PROPOSED):** save every generated explanation as JSON under `results/phase10/explanations/{dataset}_{model}_{seed}_{unit}.json` with provider, exact model name, prompt version/hash, temperature, retrieved chunk ids and generation date. Hosted models can change or be retired, so paper numbers must trace to saved files, not to live calls.
- **Spot-check (BLOCKED_ON_HUMAN):** 30 explanations (10-15 for RAG-lite) in a ready-to-fill `results/phase10/spot_check.csv`: engine, citations valid?, reasoning acceptable?, notes. Phase 10 must work end to end with `ReplayClient` before any real LLM is chosen.

### 8.8 Phase 11: RAG evaluation, Axis 3, and the planned `/v1/explain` contract

- **Relevance labels (BLOCKED_ON_HUMAN):** about 100 (query, chunk) pairs (30-40 for RAG-lite) labelled 0/1/2. Proposed rubric: 0 = irrelevant; 1 = related background but does not support a specific claim about this engine's situation; 2 = directly relevant and sufficient to support a claim. Single annotator (the user): record this as a limitation (g). Provide a ready-to-fill `data/knowledge_base/relevance_labels.csv`.
- **Axis 3, "RAG compatibility" (RECONSTRUCTED; the capsule defines it only loosely):** for each model, build queries from THAT model's top attributed sensors on a sample of engines (`evaluation.rag_sample_size: 100` already exists in `base.yaml`; its exact meaning is to be confirmed), retrieve top-k, and score (a) human relevance labels on the labelled subset and (b) the automatic tag-overlap proxy over the whole sample. Compare models with bootstrap CIs and report honestly when they are indistinguishable. Expect small differences: neural models' sensor rankings already agree closely (Kendall tau 0.80-0.90). Occlusion so far exists for GRU FD001 seed 42 only, so Axis 3 will need occlusion for all four models on the sampled engines (a new script).
- **Outputs:** `results/phase11/`; `reports/phase_11.md`.
- **Planned `/v1/explain` contract (Phase 14; PROPOSED, to be finalized with a stable OpenAPI schema):**
  - Request: `{dataset, model, unit_id, seed = 42, use_cache = true}`.
  - Response: all `/v1/predict` fields plus `explanation {status ("ok" | "insufficient_evidence" | "unavailable"), summary, findings[{claim, citations[]}], caveats[], citations[{chunk_id, doc_id, title, page, license, source_url}], validator {passed, errors[]}, llm {provider, model, prompt_version, generated_at, from_cache}}` and a `disclaimer`.
  - Status codes: 200 OK; 404 unknown engine; 503 when the LLM is unreachable and no cached explanation exists (the prediction is still available via `/v1/predict`).
  - The dashboard keeps calling ONLY the API; presentation-day fallback = the API serving cached explanations, not the dashboard reading files.

### 8.9 Proposed `rag:` config section (historical; the real section is now in `configs/base.yaml`, quoted exactly in 6.3)

```yaml
rag:
  kb_dir: data/knowledge_base
  chunk_tokens: {min: 300, max: 450, overlap: 50}
  embedding_model: BAAI/bge-small-en-v1.5      # candidate; confirm license and max length
  retrieval: {top_k: 5, rrf_k: 60, dense_candidates: 20, bm25_candidates: 20}
  llm:
    provider: ollama                           # ollama | openai_compatible | replay
    base_url: http://127.0.0.1:11434
    model: TBD                                 # decided at Phase 10 (RAM/GPU, API, or college GPU)
    temperature: 0.0
    max_tokens: 400
    api_key_env: ENGINEIQ_LLM_KEY              # only for hosted APIs; value lives in .env, never in the repo
  scale: lite                                  # lite | full (PROPOSED switch)
```

---

### 8.10 What was actually built (2026-11-10) versus the plan above (numbers: section 7B)

Sections 8.0-8.9 are the plan; this is what exists. Details and exact numbers: `reports/phase_8.md` ... `phase_14_15.md`.
- **Corpus (S21):** 5 sources + 8 authored documents = 13 documents, 162 chunks (300-450 approximate tokens, 50 overlap; PDF end matter such as references dropped). Sources: `phm08_damage_propagation` (local only), `cmapss_readme` (local only), `cmapss_users_guide_2007` (NTRS, public use), `ramasso_saxena_cmapss_review_2014` (CC BY 3.0 US), `arias_chao_ncmapss_2021` (CC BY 4.0); authored: `sensor_reference`, `engineiq_project_note`, six `note_*` synthesized notes (two quote `results/phase8/sensor_trends.csv`).
- **Retrieval:** as planned (bge-small-en-v1.5, exact inner product, BM25 with sensor-symbol tokenizer, RRF k = 60, 20 + 20 candidates, top 5), plus sub-queries per top sensor fused in the same RRF; dense backend numpy on macOS. Gold set: 20 draft queries with relevance stored as (doc_id, anchor phrase); pooled review file for the human.
- **Phase 10:** as planned (clients ollama / openai_compatible / replay; prompt v1; validator R1-R6; disclaimer from code; one retry; failure log; saved JSON), plus `phase10_summary` (pass rate, spot-check sheet). Not run with a real LLM.
- **Axis 3:** occlusion for 4 models x 200 test engines (seed 42), queries from each model's own top sensors, metrics sensor_hit@5, tag_precision (circular, secondary), share of authored evidence, cross-model evidence overlap; 40 stratified relevance pairs for the human (primary evidence once labelled).
- **Not built from the plan:** a second annotator, 100 relevance pairs (RAG-lite 40), 40 gold queries (20).

## 9. RAG compute, cost and hardware analysis (what was discussed and concluded)

Every timing and price in this section is an ESTIMATE from general knowledge, not a measurement of this project. Measure on the i7 once Phases 9-10 exist, and check provider pricing pages before spending anything.

### 9.1 What gets trained (nothing)

- The RUL models (LSTM, GRU, CNN-LSTM, LightGBM) are already trained; their weights are in `models_store/`. RAG never touches them.
- The LLM is a pre-trained model owned by someone else. Calling an API, a college GPU or local ollama only RUNS it; the weights never change and it keeps nothing between calls.
- The knowledge base is text chunks in files. Knowledge reaches the LLM only because retrieval pastes the relevant chunks into the prompt at question time.
- Fine-tuning (which would need GPUs) is not planned: costly, corpus too small, and it would destroy citation traceability. The user once asked whether they would "train my model's knowledge using their GPUs"; the answer is no.

### 9.2 Where the load actually is

**Setup, once (Phases 8-9):**

| Step | Load (ESTIMATE) |
|---|---|
| Parse PDFs, clean, chunk | Seconds; light |
| Embed about 100-200 chunks with a small open model on CPU | Seconds to about a minute on the i7; the only notable setup load |
| Build FAISS + BM25 indexes | Instant; saved to disk, nothing reruns until documents change |

**Per query (every "Explain" click):** everything except the LLM step (prediction, occlusion, query building, embedding one short query, FAISS + BM25 + RRF, prompt building, validation, rendering) takes about a second in total and barely registers on the CPU. **Only the LLM step is heavy**, and only while the answer is being written; the CPU returns to idle afterwards. Nothing runs in the background between clicks.

**Laptop stress.** On the i7 the heavy step is a short burst (fans loud, CPU near 100% for tens of seconds with a local 7B model on CPU only). Laptops throttle themselves when hot, so the worst case is slower speed, not damage. Habits: plug in the charger, keep vents clear on a hard surface, optionally use a cooling pad, run long evaluation batches in chunks. The earlier training batches (about 19 minutes for 6 jobs) were a heavier, longer sustained load than RAG bursts. The user's stated concern (S4) is to keep this load low, which the options below address.

### 9.3 Where the LLM can run (DECIDED in principle 2026-11-10, S20: local Ollama on the Windows i7 laptop's GPU; the table below is the analysis that led there)

| Option | Cost | Time per ~250-token explanation (ESTIMATE) | Laptop load | Main risks |
|---|---|---|---|---|
| Local ollama, i7 CPU only, 7B model (4-bit, about 5 GB RAM) | Free | Tens of seconds | CPU near 100% during generation | Weaker quality; loud fans; needs enough free RAM |
| Local ollama, i7 CPU only, small 1-3B model (about 2-3 GB RAM) | Free | About 10-20 s | Short CPU burst | Weakest writing quality; fine for a prototype |
| Local ollama on an NVIDIA GPU in the i7 laptop (if present) | Free | A few seconds | GPU busy briefly | Needs enough VRAM; GPU presence UNKNOWN |
| Paid API | Small (section 9.4) | A few seconds | Negligible | Needs internet, key in `.env`, international-enabled card, spending cap |
| College GPU | Free | A few seconds | Negligible | Access, network (VPN/campus only), availability on presentation day all UNKNOWN |
| Rented online GPU (Colab/RunPod style) | Hourly billing | Fast | None | Setup every session; for a few hundred short generations an API is usually cheaper and simpler. Better GPU does NOT fix the validator limits or the small corpus |
| i3 laptop as a LAN LLM server | Free | Minutes | i3 saturated | REJECTED (S11): slow, same-network requirement, college/hostel wifi often blocks device-to-device traffic |

Everything other than the LLM step (parsing, chunking, embedding, search, validation) runs about the same on either laptop; the LLM step is where hardware matters, mostly through RAM. The i3 (2 cores/4 threads, little RAM) can realistically run only a tiny model; the i7 (16 cores/24 threads) is comfortable.

**Outcome (2026-11-10):** the user's Windows laptop has an NVIDIA-class GPU (size UNKNOWN until `nvidia-smi`), which makes the "local ollama on a GPU" row the default; the Mac could not be used (Claude cannot install software there, and no suitable GPU). Model size by GPU memory (ESTIMATE, 4-bit models): 4 GB -> `qwen2.5:3b`, 6-8 GB -> `qwen2.5:7b`, 12 GB+ -> `qwen2.5:14b`. Every other option remains a config change (`rag.llm`).

**Defaults and design consequence:** keep the LLM behind the provider-agnostic interface (section 8.7) so any option is a config change. Build Phases 8-9 now (free, local, independent of this choice). Use a small local model or the `ReplayClient` during development; use a better model (API or college GPU) only to pre-generate final explanations if the user wants higher quality.

### 9.4 Cost of the paid-API route in INR (ESTIMATE; user intends two uses only)

- Usage pattern: build/test phase plus ONE presentation day to a teacher.
- Token estimate per explanation: about 2,000 tokens in (instructions + 4-5 chunks + prediction facts) and about 250 out.
- Call estimate: about 100-300 calls while building and testing (including 10-15 spot-checks), plus about 20-50 for a live demo with repeats. A few hundred calls in total.
- **Total: roughly INR 100-500, probably at the low end** with a budget model. Per-token prices are deliberately NOT stated because they change; confirm on the provider's pricing page.
- **The minimum prepaid top-up is the real cost:** providers commonly ask for about US$5 (roughly INR 400-450 at the exchange rate assumed in chat; unverified). Leftover credit usually just sits there and may expire.
- Indian cards sometimes need international transactions enabled, and payments can fail; test this well BEFORE presentation day. Set a spending cap in the provider dashboard.
- A hosted model can be updated or retired, so save every generated explanation to a file (section 8.7).

### 9.5 Hardware checks for the user (run on the i7 laptop; PowerShell)

```powershell
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors
Get-CimInstance Win32_ComputerSystem | Select-Object @{n='RAM_GB';e={[math]::Round($_.TotalPhysicalMemory/1GB,1)}}
Get-CimInstance Win32_VideoController | Select-Object Name
nvidia-smi
```

`nvidia-smi` only works if an NVIDIA driver is installed and then shows the real VRAM (the `AdapterRAM` field of `Win32_VideoController` caps at about 4 GB, so do not trust it for VRAM). Task Manager -> Performance (CPU / Memory / GPU) shows the same information graphically. Free RAM at idle is what matters for choosing a local model size.

### 9.6 College GPU: five questions to ask (not yet asked)

1. Which GPU, and how much VRAM? (Rough guide, ESTIMATE: 8 GB handles a 7B model, 24 GB about 13-30B, 80 GB about 70B.)
2. How is it accessed: SSH, a Jupyter server, a lab machine, or a job queue such as SLURM?
3. Can it be reached from the user's laptop and from the presentation room, or only from the campus network/VPN?
4. Can software (ollama or a model-serving package) be installed, and is there internet to download model weights?
5. Is it available on presentation day, or shared and possibly busy?

If it exposes an ollama-style or OpenAI-style HTTP endpoint, switching is just a URL change. If it only allows logging in and running scripts, run the generation step there and copy the saved explanations back (this also fits "every result traces to a saved file").

### 9.7 Presentation-day plan (PROPOSED; the presentation date is UNKNOWN; item 3 is BUILT)

1. Pre-generate and save explanations for a handful of engines (section 7.7 plus a Healthy and a Warning case) under `results/phase10/explanations/`.
2. Cache the embedding model and the ollama model locally; test the whole demo with wifi OFF.
3. Let the API serve cached explanations when the LLM is unreachable (`use_cache`); the dashboard still calls only the API. **BUILT 2026-11-10** (`/v1/explain` is cache-first; the dashboard shows "from cache"). Caveat: a cached file is served only if the live prediction is within 0.5 cycles of the one it was made for, so generate the demo explanations on the demo machine (LightGBM FD003 predictions differ between Windows and macOS/Linux).
4. If a paid API or college GPU is used, generate beforehand so live calls are optional; verify the card, credit and spending cap days ahead.
5. Keep screenshots or a short screen recording as a backup.
6. For pitch or introduction material, the user prefers concise, story-driven communication.
7. Rehearse once on the same laptop, on the charger, in conditions similar to the room.

### 9.8 Alternatives to RAG that were considered and NOT chosen (S1)

| Option | Verdict |
|---|---|
| Template explanations (fixed sentences filled from model outputs) | Free, instant, honest, but no documents or citations |
| Rule-based explanations from the sensor-to-component map | Free, but rules are the author's judgment, not evidence, and the map is unreviewed |
| LLM with no retrieval | Worst option for this project: no citations, higher hallucination risk, breaks the "no untraceable claims" rule |
| Fixed lookup of vetted, cited paragraphs per sensor/component | Fully traceable but static; no ranking |
| Hybrid (template for numbers + vetted paragraphs for sensor meaning) | The strongest non-RAG option; usable as a fallback behind the same explainer function |

Dropping RAG would also remove Axis 3, so the user kept RAG. A templated/hybrid explainer could still sit behind the same function as an optional safety net (idea only; not adopted).

---

## 10. Roadmap: Phases 8-16, GitHub setup, housekeeping

### 10.1 Phase checklist

Details for 8-11 are in section 8. For 9-16 the original specs were lost to truncation, so these are condensed or reconstructed.

**Status 2026-11-10 (afternoon), item by item:**

| Item | Status | Left to do |
|---|---|---|
| GitHub setup | DEFERRED by the user (S15) | 10.2 when the user wants it; `.gitignore` and `.env.example` already exist |
| Phase 8 knowledge base | DONE | human review of authored docs, notes and tags; optionally grow the corpus |
| Phase 9 retrieval | DONE | human review of the 20 gold questions + pooled file, then rerun the evaluation |
| Phase 10 explanations | CODE DONE | run with Ollama on Windows (START HERE S.3), spot-check, report |
| Phase 11 RAG evaluation | DONE (automatic) | 40 relevance labels, `eval_relevance` |
| Phase 12 three-axis comparison | DONE (provisional) | rerun after labels/explanations |
| Phase 14 full service | DONE | nothing required; optional: a stable versioned OpenAPI file per release |
| Phase 15 full dashboard | CODE DONE | look at it once by hand; demo mode = cached explanations |
| Phase 13 NGAFID | NOT STARTED | user registration + download |
| Phase 16 packaging and docs | PARTIAL | Docker, CI on GitHub, coverage, older lint/type findings, end-to-end reproduce, renames, root-script cleanup |

The checklist below is the original wording, kept for reference.

- [ ] **GitHub setup** (10.2) and save `CONTEXT.md` in the repo.
- [ ] **Phase 8 RAG knowledge base:** `SOURCES.md` complete with verified licenses; authored `sensor_reference.md`, synthesized notes, project note; `chunks.jsonl` validated; tag review (BLOCKED_ON_HUMAN); tests; `reports/phase_8.md`.
- [ ] **Phase 9 Retrieval:** embeddings + FAISS + BM25 + RRF (k=60); query builder; gold set (BLOCKED_ON_HUMAN); metrics with ablation (dense vs BM25 vs RRF); tests; `reports/phase_9.md`.
- [ ] **Phase 10 Explanation generation:** LLM interface with ollama / OpenAI-compatible / replay clients; versioned prompt; JSON output; validator (R1-R7); failure policy; saved explanations; spot-check (BLOCKED_ON_HUMAN); `reports/phase_10.md`. LLM choice decided here.
- [ ] **Phase 11 RAG evaluation:** relevance labels (BLOCKED_ON_HUMAN); Axis 3 measurement (needs occlusion for all four models); `reports/phase_11.md`.
- [ ] **Phase 12 Three-axis comparison:** Axis 1 accuracy (from Phase 5), Axis 2 uncertainty (from Phase 6, conformal before/after, raw and capped labels), Axis 3 RAG compatibility (Phase 11). Identical conditions, 5 seeds, bootstrap CIs, controls (same windows/split/cap/seeds; LightGBM engineered features documented). `RESULTS.md` is generated by a script from CSVs (no hand-typed numbers). The conclusion must be data-driven and must say plainly that accuracy is indistinguishable; do not name an overall winner unless the three axes and CIs support it. Known going in: accuracy tied; after conformal calibration validation coverage is near nominal for all models; test shortfall is largely the label-cap artifact; LightGBM has narrower intervals but the lowest raw-test coverage (cap artifact).
- [ ] **Phase 14 Full service:** `/v1/explain` (grounded, validated), typed pydantic responses, stable versioned OpenAPI for the future frontend team, error handling (404/503), cache, tests.
- [ ] **Phase 15 Full dashboard:** calls the API only; shows the explanation with citations (chunk, document title, page, license) and validator status; handles 503; limitations always visible; presentation-day demo mode.
- [ ] **Phase 13 NGAFID anomaly module:** separate module (`src/engineiq/ngafid/`), never merged into the RUL pipeline. The user must register and download data into `data/ngafid/` (BLOCKED_ON_HUMAN). Until then build with synthetic fixtures behind a clean interface; never fake data. Exact brief text unavailable.
- [ ] **Phase 16 Packaging and docs:** Docker + docker-compose (Python 3.13 pinned; Docker Desktop requirements on the user's laptop UNVERIFIED), GitHub Actions CI (Python 3.13), Makefile substitute (`tasks.py`), `requirements.lock`, `.gitignore`, `.env.example`, README, `LIMITATIONS.md`, `docs/MODEL_CARD.md`, a `make reproduce` equivalent (raw data -> `RESULTS.md`), coverage >= 80% of `src/`, ruff and mypy clean, final sweep that every number and citation traces to a file.

### 10.2 GitHub setup plan (PROPOSED; give the user these ONE STEP AT A TIME)

1. **Decide visibility.** Recommended: Private until the licenses in `SOURCES.md` are reviewed; it can be made public later (review this file's local path and username first).
2. **Check Git:** `git --version`. If missing, install Git for Windows from git-scm.com and reopen the terminal.
3. **GitHub account and EMPTY repo:** on github.com create a new repository (for example `engineiq`), Private, and do NOT add a README, .gitignore or license there (the local project already exists; adding them causes an unrelated-histories conflict).
4. **Size check** (GitHub rejects files over 100 MB and warns above 50 MB); from the project root:

```powershell
Get-ChildItem -Recurse -File -ErrorAction SilentlyContinue |
  Where-Object { $_.FullName -notmatch '\\\.venv\\' -and $_.Length -gt 50MB } |
  Select-Object FullName, @{n='MB';e={[math]::Round($_.Length/1MB,1)}}

Get-ChildItem -Directory | Where-Object Name -ne '.venv' | ForEach-Object {
  $s = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  [pscustomobject]@{Folder=$_.Name; MB=[math]::Round($s/1MB,1)}
}
```

5. **`.gitignore` BEFORE the first commit** (verify with `git status` that no `.env`, `.venv` or huge files are listed). **It already exists (written 2026-11-10) and goes further than the proposal below:** it also ignores `venv/`, `.DS_Store`, LaTeX build files, `data/knowledge_base/raw/`, `data/knowledge_base/processed/chunks_local.jsonl` (local-only sources) and `jobs/`. `tools/overnight_runner.sh` is not ignored (delete it before the first commit if unwanted). Check it with `git check-ignore -v <path>` after `git init`. Original proposal, for reference:

```
# environment and secrets
.venv/
.env
# python and tool caches
__pycache__/
*.pyc
.pytest_cache/
.mypy_cache/
.ruff_cache/
*.egg-info/
.ipynb_checkpoints/
# large or regenerable artifacts (decide after the size check)
models_store/
data/processed/
data/knowledge_base/index/
# results: commit CSV/JSON/PNG; consider ignoring large arrays
# results/**/predictions/*.npz
# third-party data whose redistribution terms are unverified
data/raw/*
!data/raw/CHECKSUMS.txt
data/knowledge_base/raw/
data/ngafid/
# editor and OS
.vscode/
Thumbs.db
```

   Because raw data is not committed, add a documented download step (the PHM Society mirror URL in section 5.1; `CHECKSUMS.txt` stays in the repo so downloads can be verified). If `models_store/` is not committed, document how to regenerate it (`python -m engineiq.training.run_all`, `run_gbm`) or publish it separately (for example as a GitHub Release asset if sizes allow).
6. **`.env.example`:** key names only, no values: EXISTS (`ENGINEIQ_API=http://127.0.0.1:8000`, `ENGINEIQ_LLM_KEY=`).
7. **First commit and push:**

```powershell
git init
git branch -M main
git config user.name "<your name>"
git config user.email "<your GitHub email>"
git add .gitignore
git status
git add .
git status
git commit -m "Phases 0-7b: EngineIQ baseline (data, models, uncertainty, attribution, service, dashboard)"
git remote add origin https://github.com/<your-username>/engineiq.git
git push -u origin main
```

   Expect a browser sign-in prompt on the first push (Git Credential Manager, bundled with Git for Windows); GitHub does not accept account passwords for pushes. LF/CRLF warnings on Windows are normal.
8. **Add `CONTEXT.md`** to the project root, commit and push it.
9. **Habit:** commit at the end of every phase (message like `phase 8: knowledge base`), refresh `CONTEXT.md` first, never commit `.env`.
10. **If a secret is ever committed:** revoke or rotate the key immediately; deleting the file is not enough because git history keeps it.
11. **Reproducibility metadata:** `_git_sha()` will start returning real SHAs for new runs; older result metadata keeps "unavailable". Note this in `docs/MODEL_CARD.md`.
12. Later (Phase 16): LICENSE choice (the dataset and document licenses constrain it; do not pick one for the user), GitHub Actions CI.

### 10.3 Outstanding housekeeping (none of this blocks RAG)

- Phase 0 leftovers: DONE: Makefile substitute (`tasks.py`), ruff/mypy runs (results in START HERE S.0b), CI file, `requirements.lock`. LEFT: Docker; fixing the older findings (about 38 mypy, 27 ruff).
- Phase 2 EDA revisit before publication (trend scores, correlations, plots, `feature_selection_{subset}.json`). Partly covered by `results/phase8/sensor_trends.csv`.
- DONE: `docs/MODEL_CARD.md` and `LIMITATIONS.md` (keep them in step with sections 2.4 and 11).
- Rename the two `app.py` files to `service/api.py` and `dashboard/streamlit_app.py` (update the run commands and the test import).
- Move or delete the throwaway scripts in the project root (`check_*.py`, `show_runs.py`, `make_structure.py`) before the repo is shared.
- Optional: a service test for the display guard; decide whether LightGBM's displayed prediction should be the quantile-median head; clean up `train_seconds` in the run metadata.
- DONE: `reports/phase_8.md` ... `phase_14_15.md`; keep `reports/BLOCKERS.md` current. If the Windows folder still has `reports/phase_0.md` ... `phase_7b_*.md`, copy them into the Mac-derived copy.
- Coverage: 54% of `src/`; the gap is the training, plotting and paper scripts (0%) and the CLI parts of the uncertainty/attribution runners (open decision 14).
- Delete `jobs/` and `tools/overnight_runner.sh` when no longer wanted (overnight runner of 2026-11-10).
- Human review of the sensor-to-component map (s6, s10, s12, s15, s17), ideally by a domain expert before publication.

---

## 11. Deviations from the original brief (record in `docs/MODEL_CARD.md` and `LIMITATIONS.md`)

**Made and in effect:**
- Python 3.13.9 instead of 3.11.
- `tasks.py` instead of a Makefile; a CI file exists but has never run (no GitHub repo); no Docker; no pre-commit. Git is DECIDED (S3) but deferred (S15); run metadata records `git_sha = "unavailable"`.
- Phase 2 (EDA) skipped.
- Split counts differ from the brief's prototype numbers (different unit shuffle; totals match).
- LightGBM trained by a separate script (`run_gbm.py`) instead of `--model lightgbm`.
- LightGBM quantile fix A (`boost_from_average=False`), chosen on validation pinball loss only.
- Conformal calibration applied to all models identically; before and after both reported.
- Phase 7 local attribution examples exist for seed 42 only; the Phase 11 occlusion covers all 4 models and all 200 test engines, also seed 42 only.
- Permutation importance measured on validation windows with capped labels.
- Service: interval q from all validation engines; display guard; seed-42 model only; `/v1/explain` serves a saved explanation only for the same prediction (0.5-cycle tolerance).

**Added 2026-11-10:**
- RAG-lite scale in practice (13 documents, 20 gold queries, 40 relevance pairs) (S21).
- Two knowledge-base sources local use only (PHM08 paper, dataset readme).
- Exact numpy dense search on macOS instead of FAISS (OpenMP crash); FAISS elsewhere.
- Axis 3 measured on seed 42 only; tag proxy kept as secondary evidence (circular).
- `tasks.py` instead of a Makefile; Docker not built yet.

**Earlier list of possible deviations (status 2026-11-10):**
- RAG-lite scale instead of 20-40 documents: IN EFFECT (13 documents, S21).
- Chunk window or embedding model adjusted to avoid truncation: NOT NEEDED (bge-small accepts 512 tokens; 0 of 162 chunks truncated).
- Exact numpy search instead of FAISS: IN EFFECT on macOS only, for a different reason (OpenMP crash with PyTorch, not a missing wheel).
- PHM08 paper used locally only: IN EFFECT (S16), and the dataset readme too (S26).
- LLM on a college GPU or paid API: NOT CHOSEN; local Ollama on the Windows GPU instead (S20), which matches the brief's ollama framing.

---

## 12. Mistakes made (do not repeat)

**Earlier sessions:** claimed `train_seconds` was unaffected by sleep (wrong); misread LightGBM validation coverage (it was really frozen upper heads); printed "roughly calibrated" from coverage alone; several missing or misplaced files (`seeding.py`, `logging_utils.py`, `gbm.py`, `check_phase3.py`, nested `configs/configs`, an unsaved replacement script); a wrong "about 90 minutes" batch estimate against a real 16 h wall clock.

**Previous session:**
1. Guessed the `build_model` signature (passed `cfg.models[name]`; it wants the WHOLE `cfg.models`). Fixed.
2. Said a "no FastAPI" check must print nothing; the dashboard docstring legitimately mentions FastAPI. A check should target `from fastapi` / `FastAPI(`.
3. Promised the Phase 6 interval would be "much narrower" for gru engine 34; it was 0-26. Do not promise numbers not yet seen.
4. Repeated the build-order question many times; the user never answered and simply proceeded in the planned order.
5. **Two files are both named `app.py`.** The user pasted service code into the dashboard file and the old service code stayed in the service file; this caused hours of `{"detail":"Not Found"}` confusion (Streamlit was running a FastAPI app). Fixed by writing both files from the terminal with `@' ... '@ | Set-Content -Encoding utf8`. LESSON: always verify file contents with `Select-String` after any paste; prefer terminal-written files or `code <path>` plus a breadcrumb check; consider renaming to `service/api.py` and `dashboard/streamlit_app.py`.
6. The YAML file got corrupted by stray text from a different edit; fixed by replacing the whole file.
7. Hand-pasting long code blocks gets truncated: ask the user to use the Copy button or write via the terminal. Note: `Set-Content -Encoding utf8` on Windows PowerShell 5.x writes a UTF-8 BOM; Python reads it fine, but be aware.

**Session of 2026-10-23:**
8. Reassured the user about laptop load by comparing it with the earlier training batches, assuming the i7 was the training machine. Claude had asked which laptop trained the models and the user never answered, so that is UNCONFIRMED.
9. Ended nearly every reply with "Want to start Phase 8 now?" although the user had not asked to be nudged (same failure as 4). Ask at most one question, only when it blocks the next step; when the user says go, go.
10. Hardware, timing and price figures given in chat were estimates from general knowledge, and some were inconsistent between replies (for example embedding time on the i7 was "several seconds" in one reply and "about a minute" in another). Treat them all as ESTIMATE; measure before quoting.
11. A recap presented "RAG-lite" as if it were settled although the user never explicitly accepted it. Keep it PROPOSED until the user says so.

**Session of 2026-11-10:**
12. Several numbers in this file did not match the results files (listed in S.0). Before quoting a number, read it from `results/`.
13. Claude briefly left a temporary file in the project root (deleted with the user's permission). Write scratch files outside the project folder.
14. The first paper PDF sent had two table cells rounded differently from the files (fixed with half-up rounding in `docs/paper/tables.py` and re-sent).
15. Claude told the user the dataset `readme.txt` "would add very little", then found it is the only source naming the FD003 fault modes and included it (local only). Check a source's content before judging its value.
16. Two segmentation faults from OpenMP clashes (FAISS + PyTorch; PyTorch + LightGBM in one process). Run each heavy step in its own process; `tasks.py` does.
17. A sensor phrase lowercased an acronym ("lPT coolant bleed"). Fixed with a test; outputs patched; the rerun (job 006) confirmed identical numbers.
18. Claude read the user's "Don't do phase 10" literally and stopped Phase 10 work; the user meant "don't keep me up". Confirm the intent of terse instructions when the cost of misreading is a lost night.
19. The overnight runner runs jobs one after another: job 005 waited 3 hours for a model that never came and held back jobs 006-008 until 05:33. Put long waits last, or give them short timeouts.
20. The 06:00 check-in read the overnight results, but the Mac disconnected before they were written into this file; they were recorded only in the afternoon. Write results into the project files first, then report.
21. Type errors in the new code (8 on the Mac's mypy, 17 with stricter pandas stubs) were found only by the end-of-night check (job 008). Run mypy and ruff on new modules as they are written, not at the end.

---

## 13. How to work with this user

- **Level and platform:** the project now lives on two machines: the MacBook Air (macOS Terminal, zsh) and, for Phase 10 onwards, the Windows i7 laptop (PowerShell in VS Code). Always say which machine and which terminal. Beginner with the tooling; says "tell me exactly where". Give numbered, exact steps; say what output to paste back and what correct output looks like.
- **End every reply with "exact next steps"** (explicit request on 2026-11-10: "keep telling what are the exact next steps"): a short numbered list of who does what next, in very brief form.
- **Minimise what the user must do, especially late at night.** The user prefers Claude to do everything it can itself (downloads, checks, decisions within the rules) and to ask only for what truly needs a human. One combined copy-paste command beats several steps. Say plainly when something cannot be done from Claude's side and why (for example: Claude's shell cannot reach NASA/MDPI/Hugging Face; Claude's safety check blocks installing software on the user's Mac).
- **Delegation is common:** "check again yourself and proceed", "do the rest yourself", "do whatever is required". Then decide within the hard rules, record the decision in this file (section 3) and say it in one line; keep every choice reversible.
- **Unattended work:** the user is happy to leave the Mac on overnight for Claude to keep working (they did on 2026-11-10 with `tools/overnight_runner.sh`). Before they leave: everything that needs them first, then a short checklist (charger, lid open, Terminal window open, Claude app open).
- **Terse messages can be ambiguous** ("Don't do phase 10" meant "I need to sleep", not "skip Phase 10"). When a short instruction would cost a lot if misread, confirm in one line.
- **Skills the user invokes:** `/improve` (rewrite the prompt, then answer it), `/brief` (one short reply), `/humanizer`, `/blog`, `/review-paper`, `/html-maker`; they are OFF unless typed.
- **Pace:** one step at a time; ask for the output and verify before moving on. Do not claim success without seeing output.
- **Never assume a file is in place:** have the user verify with `dir`, `Select-String` or `Get-Content`.
- **Clear status language:** distinguish done / not done / needs the user / does not block anything. Keep the user's required actions minimal.
- **Questions:** do not ask the same question repeatedly. If the user has not answered, pick a sensible default, state it in one line, and proceed. When the user says "do whatever is best", decide and explain briefly.
- **Honesty:** be explicit about uncertainty (UNCONFIRMED / ESTIMATE); never invent numbers, sources, prices or timings.
- **Style:** the user writes casually, informally and in shorthand (typos are normal; infer intent). Their communication is direct and iterative: they give precise directional feedback and prefer to REVIEW A PLAN BEFORE EXECUTION. Use a warm, genuine tone, never aggressive.
- **Code delivery:** for technical builds the user wants complete, copy-pasteable files with explicit file placement (full path, "replace the entire file"), and a verification command afterwards. Long pastes get truncated, so prefer files written from the terminal or the editor's Copy button.
- **Pitch and presentation material:** concise and story-driven.
- **How they decide:** they ask many "what if" questions to explore options (cost, hardware, scale) and then decide. Answer directly, give a recommendation, keep option lists short, and record the outcome so it is not re-asked.
- **Context:** based in India (time zone IST; costs should be quoted in INR; international card payments can be a hurdle); has access to college GPUs of unknown specification; will present the project to a teacher on a date not yet given; has a mentor who reviews the paper; interested in research publication; owns a Windows i7 laptop (with a GPU), an i3 laptop (unused) and a MacBook Air.
- **Install hygiene:** the user wants everything installed to be removable later; record every install in `INSTALL_LOG.md` with its removal command (S24).

---

## 14. Questions the user already asked (answered; do not re-explain from scratch)

| User question (paraphrased) | Answer given, in short |
|---|---|
| Will RAG cost money? | Retrieval, embeddings and the documents are free. Only the LLM step can cost: local ollama is free; a paid API is pay-per-token |
| Is the knowledge base confirmed? Is there a better one? | Not confirmed. Only the PHM08 PDF is known to exist; all licenses are unverified. No ready-made authoritative open turbofan-maintenance corpus exists; real manuals are proprietary. The KB will be small and honest |
| What if I use paid online GPUs? | A rented GPU improves model size and speed but not the validator limits or the small corpus; it bills hourly and needs setup each session. For a few hundred short generations an API is usually cheaper and simpler |
| What if we make a small version of RAG? | "RAG-lite" (8.1): saves the user's time, not compute; integrity rules unchanged; weaker Axis 3 statistics. The user did not explicitly accept it |
| Difference between running on the i3 7th-gen U and the i7 14650HX? | Everything except the LLM step is similar. The LLM step differs, mostly through RAM: the i3 only manages a tiny model slowly, the i7 is comfortable (estimates in 9.3) |
| Won't the i7 be stressed a lot? | Only briefly during LLM generation; laptops throttle rather than break; plug in and keep vents clear; the training batches were heavier. An API or college GPU removes the load |
| How does the paid API work? | The prompt is sent over the internet to the provider's GPUs and text comes back; needs an account, prepaid credit, an API key in `.env`; billed per token; save outputs because hosted models change |
| So I train my model's knowledge using their GPUs? | No. An API only runs a pre-trained model. Knowledge is pasted into the prompt at query time (that is RAG). Fine-tuning is not planned |
| What would the API cost in INR for two uses? | Roughly INR 100-500 total (ESTIMATE); the minimum top-up (about US$5) is the real cost; check the card works internationally; pre-generate for the demo |
| What if I use my college's GPUs? | Free and possibly the best quality, but access and network are unknown; five questions to ask (9.6); build Phases 8-9 now, decide at Phase 10 |
| Recap the "training load" of RAG | RAG has no training; only the LLM step is heavy; options table in 9.3 |
| When does RAG load the system? Give a live example | Setup once (embedding is the notable part), then per click about a second of light work plus one LLM call (section 8.0 flow; 9.2) |
| What else if we do not use RAG? | Templates, rules, fixed lookup, hybrid (9.8). The user chose to keep RAG |
| Is RAG an LLM? I do not want load on my laptop | The LLM is just the writing step; keep it light with a small model, an API, a college GPU, or pre-generated saved explanations |
| Can the i3 run the LLM and send data to the i7? | Possible with ollama on the LAN (`OLLAMA_HOST=0.0.0.0`, firewall rule, the i3's IP), but slow and network-fragile. The user then decided to do everything on the i7 |
| (Decision) Everything on the i7; save memory; use GitHub; then start Phase 8 | DECIDED (S2, S3); next actions in 1.3 |
| Write a context.md covering everything | Produced v3, then this v4 with full history (section H), cold-start guide and prompt pack |
| Give me a prompt that produces the best research paper; simulate whatever is missing | Declined to simulate results (research-misconduct risk and a breach of Hard Rule 1); gave an integrity-first prompt (P3) that uses only real results and marks the rest `[PENDING]`; the Mode A paper draft followed |
| (2026-11-10) Explain the mentor's five points first, then list the most similar papers | Explained (format like related papers, real related work, 1-2 pages shorter, stronger contribution, comparison with published results); listed the closest C-MAPSS uncertainty/conformal papers; the IEEE paper followed |
| Use the GNSS minor-project report as a reference but copy nothing | Used only for structure; no text copied |
| What is the plan for RAG and the whole process? | Phases 8-11 as in section 8: knowledge base -> retrieval -> generation + validator -> evaluation (Axis 3) |
| Delete what you installed later; keep a record | `INSTALL_LOG.md` lists every install and created file with removal commands (S24) |
| Why can't you download the PDFs yourself? | Claude's shell cannot reach NASA NTRS, MDPI or Hugging Face, and the Chrome extension was not connected; the user ran the curl commands (one site refused curl, so that PDF was saved from the browser) |
| What difference would the dataset readme make? | First answer: little. Corrected after checking: it is the only source naming the FD003 fault modes, so it was included, local use only (S26) |
| Check the authored docs yourself and proceed; I'll leave the laptop overnight | Claude re-checked both docs against the PDF, configs and results (all numbers matched) and worked through the night (sections H.2, 7B) |
| What will you do tonight and what is left? | Answered with the plan and the remaining human tasks; START HERE S.5 is the current list |
| What is this? ("Python quit unexpectedly" window) | A crash of one overnight job: PyTorch and LightGBM in one process on macOS (OpenMP). Click OK; fixed by one model per process |
| Why no Phase 10 work? Cover the maximum overnight | Claude had taken "Don't do phase 10" literally; Phase 10 code was then finished; a real run needs an LLM (asked which) |
| Can we test with a limited set rather than a big model? | Yes: 7 engines with a small model (S23) |
| Move Phase 10 to Windows (GPU); finish everything else; write a detailed CONTEXT.md for a seamless handoff | Done: v6 that night, this v7 in the afternoon; START HERE S.3 is the Windows procedure |
| Anything else, can I sleep? Is it running? | Yes; keep the charger in, lid open, Terminal and the Claude app open |
| Extensively update CONTEXT.md | This v7 (S29) |

---

## 15. Glossary

- **RUL (Remaining Useful Life):** cycles left before failure; capped at 125 in labels.
- **C-MAPSS / FD001 / FD003:** NASA's simulated turbofan run-to-failure datasets; FD001 = one condition, HPC fault; FD003 = one condition, HPC + fan faults.
- **HPC / LPC / LPT / HPT:** high/low-pressure compressor, low/high-pressure turbine.
- **MC Dropout:** keeping dropout active at prediction time and sampling many passes to get a spread (uncertainty).
- **Quantile regression:** training models to predict a chosen percentile (for LightGBM intervals); **pinball loss** is its training/validation loss.
- **Conformal calibration:** widening raw intervals by a constant fitted on held-out data so coverage approaches the nominal level.
- **PICP / MPIW:** prediction-interval coverage probability / mean prediction-interval width.
- **NASA score:** the asymmetric C-MAPSS metric that penalises late predictions more than early ones.
- **Permutation importance:** how much error rises when one feature is shuffled (global). **Occlusion:** replacing one feature in one window by the training mean and looking at the prediction change (local); delta = occluded - original, negative means the feature was pushing RUL up.
- **Kendall tau:** rank agreement between two importance rankings.
- **RAG:** retrieval-augmented generation: retrieve relevant text, paste it into the LLM's prompt, generate an answer that cites it.
- **Chunk:** a 300-450-token passage of a source document, the unit that is embedded, retrieved and cited.
- **Embedding / FAISS:** a vector representation of text / a library for nearest-neighbour search over vectors.
- **BM25:** a keyword-based ranking function. **RRF (Reciprocal Rank Fusion):** merges several rankings by summing 1/(k + rank), here k = 60.
- **LLM / ollama / API key:** large language model / a tool for running open LLMs locally / the secret string that authorises calls to a hosted LLM (kept in `.env`, never committed).
- **Token:** a word piece (about three quarters of a word); LLM APIs bill per token.
- **Validator:** the check that every cited chunk exists and was retrieved (it cannot check that the reasoning is correct).
- **Axis 1 / 2 / 3:** accuracy / uncertainty quality / RAG compatibility, the three comparison axes of the research question.
- **BLOCKED_ON_HUMAN:** a task only the user can do (download, labelling, review); mark it in `reports/BLOCKERS.md` and build around it.
- **Gold set / gold labels:** questions with the chunks that should be retrieved for them; used to score retrieval. Here relevance is stored as (doc_id, anchor phrase) so it survives re-chunking.
- **Pooling:** collecting every chunk that any retriever ranked high but that is not labelled yet, so a human labels them once for all retrievers (`gold_review_pool.csv`).
- **Recall@k:** share of the relevant chunks found in the top k. **MRR (mean reciprocal rank):** average of 1 / rank of the first relevant chunk (0 if none in the top 20). **nDCG@5:** a ranking score that rewards relevant chunks near the top, 1 = perfect.
- **Jaccard overlap:** size of the intersection of two sets divided by the size of their union; here, how many of two models' top-5 retrieved chunks are the same for one engine.
- **sensor_hit@5:** share of the top-5 retrieved chunks that mention at least one of the model's top sensors. **tag_precision:** share of retrieved chunks whose component tags match the top sensors' components (circular, secondary).
- **Relevance label 0/1/2:** 0 irrelevant; 1 related background that does not support a specific claim about this engine; 2 directly relevant and enough to support a claim.
- **Query builder / sub-queries:** turns one prediction into a main query plus one question per top sensor; all their rankings are fused with RRF.
- **Local-only source:** a document used on the user's own machines but never committed or published (unverified redistribution terms): the PHM08 paper and the dataset readme.
- **Synthesized note:** a short knowledge-base document written by Claude in its own words from the listed sources, with general background marked as such; not an official manual.
- **bge-small-en-v1.5:** the open embedding model used for dense retrieval (MIT, 512-token input, 384 dimensions).
- **Prompt version:** `explain_v1@<12 hex>`, the prompt file's name plus the start of its hash; saved with every explanation.
- **Validator rules R1-R7:** R1 valid JSON in the schema; R2 cited chunks exist; R3 cited chunks were retrieved for this request; R4 every finding cited (unless insufficient evidence); R5 numbers, health state and summary sensors match the prediction or the evidence; R6 no manual/regulator references unless in the evidence; R7 disclaimer (added by code).
- **Cache-first `/v1/explain`:** the service returns a saved, validated explanation for the same prediction if one exists, else generates one, else 503.
- **OpenMP clash:** two libraries (PyTorch, LightGBM, FAISS) each loading their own OpenMP runtime in one process; on macOS this crashed with a segmentation fault. Remedy: separate processes.
- **Ollama:** a program that downloads and runs open LLMs locally and serves them at `http://127.0.0.1:11434`; uses an NVIDIA GPU automatically.
- **Overnight runner:** `tools/overnight_runner.sh`, a loop the user started on the Mac that ran Claude's job scripts from `jobs/queue/` (2026-11-10 only).
- **`RESULTS.md`:** the generated three-axis results file; regenerate with `python tasks.py results`, never edit by hand.

---

## 16. Generation log (how this file evolved)

See section H.1 for the full lineage table (generations -1 to 7). Short form:

| Gen | What | When |
|---|---|---|
| -1 | Earlier concept (C-MAPSS, XGBoost + LSTM + SHAP), scoped but never built | Before the brief |
| 0 | `AGENT_BRIEF`: the 16-phase master build prompt for an AI coding agent | Project start |
| 1 | The pasted "capsule", truncated mid-sentence in the Phase 8 spec | Before gen 2 |
| 2 | `CONTEXT.md` draft: full state through Phase 7b | Fri 2026-10-23, about 02:55 IST |
| 3 | `CONTEXT.md` v3: RAG design, compute/cost/hardware analysis, decision register, answered-questions log, GitHub plan | 2026-10-23 |
| 3a | Research-paper draft (Mode A) | 2026-10-23 |
| 4 | v4: adds full history (H), START HERE, prompt pack, comprehension check, deliverables inventory | 2026-10-23 |
| 5 | v5: Mac move, GitHub deferred, PHM08 option B, anonymous IEEE paper finished, Phase 8 code done, numbers corrected against results files | 2026-11-10 |
| 6 | v6: knowledge base finished (13 docs), Phases 9, 11, 12 run; Phases 10, 14, 15 coded; part of 16; overnight runner; Phase 10 handed to Windows (START HERE S.3) | 2026-11-10 (night) |
| 7 | THIS FILE (v7): overnight results recorded (S.0b), new code made mypy-clean, every section refreshed: environments of both machines, exact config, RAG module facts, results of Phases 8-16 (section 7B), Definition-of-Done status, decisions S24-S29, new traps, mistakes, Q&A, glossary, prompts | 2026-11-10 (afternoon) |

**Next generation (v8) should record:** the Windows setup outcome (copy, environment, test count on Windows, GPU model and memory), the Phase 10 outcome (Ollama model, pass rate from `results/phase10/summary.json`, spot-check result, prompt version), relevance-label results and the final Axis 3, any change to `RESULTS.md`, GitHub status, Docker, and which machine is now the reference copy (open decision 13). **Older note (v5 plan):** GitHub status (repo URL, visibility, first commit), the RAG scale and LLM decisions, `SOURCES.md` outcomes (documents included or excluded and why), Phase 8 results (document and chunk counts), any change to the open decisions in section 1.4, and an updated START HERE pointing at the new next step. Use prompt P2 (section 17).

---

## 17. Prompt pack

Four ready-to-paste prompts. P1 starts a new chat with another LLM; P2 produces the next version of this file; P3 writes the research paper; the comprehension check verifies that a receiving LLM really understood this file.

### P1. Starter message (paste together with this file)

```text
I'm pasting my project context file (CONTEXT.md) below. Read all of it.
Then follow its START HERE section: give me a 6-8 line status in your own words,
name the next action, and ask me at most ONE question. Do not ask me to re-explain
anything that is already in the file. I'm now on my Windows laptop (PowerShell in
VS Code) to do Phase 10 (START HERE S.3); the project was last worked on on my Mac.
I'm a beginner: one step at a time, exact commands, tell me which terminal, and tell
me what the correct output looks like. End every reply with the exact next steps.
Never invent numbers, citations, prices or timings; keep every ESTIMATE and
UNCONFIRMED tag. If I say something that contradicts the file, I'm right: tell me
which line to update.

[paste CONTEXT.md here]
```

(On the Mac, replace the second sentence of the paragraph with "I'm on my Mac (Terminal, zsh)".)

### P2. End-of-session update prompt (produces the next version of this file)

```text
Update my CONTEXT.md to the next version using everything we did in this chat.
Rules:
1. Keep every existing section and its number. Bump the version line and the date.
2. Move finished items from NEXT to DONE, citing the output I pasted (if I did not
   paste output, mark the item UNCONFIRMED).
3. Add new decisions to the Decision register (section 3), new mistakes to section 12,
   a new row to the Generation log (section 16), and a new entry to the history (section H).
4. Update START HERE so the next LLM begins at the correct step.
5. Never invent numbers, files, results or sources. Keep ESTIMATE / PENDING / PROPOSED tags.
6. Output the whole file as a downloadable .md file if you can; otherwise as one Markdown
   code block. Then list in 5 lines what changed.
```

### P3. Research-paper prompt (paste together with this file)

**Status note (2026-11-10):** a finished, anonymous two-axis IEEE paper already exists (`docs/paper/EngineIQ_IEEE_paper.tex` / `.pdf`, tables generated by `docs/paper/build.py` from `results/`). Use P3 (Mode B) only for a three-axis version once Phase 10 explanations and the human relevance labels exist; update its integrity rule 5 to "0 of 24 test-set pairs distinguishable" and take Axis 3 numbers from `RESULTS.md`.

```text
ROLE
You are a senior ML-for-prognostics researcher and scientific editor. Write a complete, submission-grade research paper on the EngineIQ project, using ONLY the attached CONTEXT.md as the source of truth.

TARGET
A peer-reviewed prognostics/ML venue (PHM Society conference or IEEE-style conference). 8-10 pages equivalent, double-column style but delivered as Markdown with LaTeX-ready math. Include a short list of 3 alternative titles.

WORKING TITLE
"Does the Most Accurate RUL Model Also Give the Most Trustworthy Uncertainty and Explanations? A Three-Axis Study on C-MAPSS with Retrieval-Grounded Explanation"

INTEGRITY RULES (non-negotiable; override any urge to make the paper look stronger)
1. Use only numbers, tables and findings present in CONTEXT.md. Never invent, estimate, round up or "simulate" results.
2. Anything not yet measured (RAG retrieval metrics, Axis 3 results, human relevance labels, spot-check results, NGAFID results, final three-axis table) must appear as a placeholder like [PENDING: results/phase11/<file>] and the paper must be written so it remains truthful with the placeholder unfilled (describe the method and protocol, not outcomes).
3. Cite only works you are highly confident exist, with exact bibliographic details you are sure of. Mark EVERY reference [VERIFY]. Never invent DOIs, page numbers or quotes. Suggested core set (verify each): Saxena et al. PHM08 damage-propagation paper; the NASA C-MAPSS user's guide; LSTM (Hochreiter & Schmidhuber); GRU (Cho et al.); MC Dropout (Gal & Ghahramani); LightGBM (Ke et al.); quantile regression (Koenker); conformal prediction (Vovk et al. / Angelopoulos & Bates tutorial); RAG (Lewis et al.); Reciprocal Rank Fusion (Cormack et al.); BM25 (Robertson & Zaragoza); FAISS (Johnson et al.); bootstrap (Efron). Add others only if certain.
4. Keep every limitation in CONTEXT.md section 2.4 (including a-h). State plainly: C-MAPSS is simulated; not certified for aviation decisions; sensor-to-component map is unreviewed; validator checks citations exist, not that reasoning is correct.
5. Do not claim a winning model. The data show no accuracy difference (all 12 paired-bootstrap pairs straddle zero).

STORY TO TELL (frame honestly; this is the contribution)
- Three-axis evaluation framework (accuracy, uncertainty quality, RAG compatibility) and the research question.
- A well-controlled negative/null accuracy result with engine-level bootstrap CIs and paired tests across 5 seeds.
- Uncertainty: raw MC Dropout is badly overconfident; conformal calibration restores validation coverage; the test-coverage shortfall is largely a label-ceiling artifact of the RUL cap (125 vs labels up to ~145), shown with a capped-vs-raw analysis.
- A methodological lesson: the LightGBM upper-quantile failure caused by the capped label (about 30% of windows at the ceiling), its diagnosis, and the fix; note that pre-fix numbers were invalid.
- Attribution: permutation importance plus occlusion; stability across seeds and models (Kendall tau); component roll-up with the explicit caveat on the unreviewed map.
- Retrieval-grounded explanation design: curated corpus, hybrid FAISS+BM25 with RRF, structured JSON output, citation validator; present as designed protocol, with results as placeholders unless CONTEXT.md contains them.
- Reproducibility: leakage controls (split by engine, scalers fit on train only), seeds, saved artifacts, every number traceable to a file.

REQUIRED STRUCTURE
Title; Abstract (150-200 words, no unsupported claims); Keywords; 1 Introduction (problem, gap, 3-4 bullet contributions, each backed by CONTEXT.md); 2 Related Work (brief, cautious, [VERIFY] citations); 3 Data and Problem Setup; 4 Methods (labels and windows, 4 models, uncertainty, conformal calibration, attribution, health states, RAG pipeline, validator, three-axis protocol); 5 Experimental Protocol; 6 Results (accuracy table with CIs, uncertainty tables, cap analysis, attribution findings, RAG results as placeholders); 7 Discussion (what the evidence does and does not support); 8 Limitations and Threats to Validity; 9 Ethics and Responsible Use; 10 Reproducibility Statement; 11 Conclusion and Future Work; References; Appendices (hyperparameters from base.yaml, per-seed details, tagging rules, prompt, validator rules, figure and table index).

FIGURES AND TABLES
Specify each with a caption and the exact results/ file it comes from (for example results/phase5 plots, results/phase7/component_importance.csv). Draw simple diagrams as Mermaid or ASCII where useful (pipeline, three-axis design). Never fabricate a plot's data.

STYLE
Precise, neutral, third person, no hype, no "state-of-the-art" claims without evidence. Define every acronym once. Report effect sizes and CIs, not just point estimates. Use hedged language for results with small n (for example about 25 end-of-life test engines).

OUTPUT, IN THIS ORDER
A. The full paper.
B. A claim-to-source table: every numerical claim -> section of CONTEXT.md and results/ file.
C. A placeholder list: everything still [PENDING], with the phase that produces it.
D. A reference-verification checklist for the user.
E. A reviewer's-eye critique: the 8 weakest points a skeptical reviewer would raise, with honest mitigations.
F. A 5-line "what to run next to turn placeholders into results" list.

MODE
Mode A (default): write the paper as of the current project state. Mode B: if I paste newer results files or an updated CONTEXT.md, regenerate with the placeholders filled and the conclusions updated to match the data.
```

### Comprehension check (for the user to quiz a receiving LLM; answers are in this file)

Ask the receiving LLM these ten questions BEFORE it starts working. Compare with the key.

1. What is the next action, and on which machine?
2. Which model is best on accuracy?
3. What is the RUL cap, and why does it matter?
4. Which number must never be quoted as a speed?
5. Why must heavy steps run in separate Python processes, and what is different on macOS?
6. Where will the LLM run, which model, and what must be set in the config?
7. How big is the knowledge base, and which sources may never be committed?
8. What does Axis 3 show so far, and what is still missing?
9. What can the citation validator not check?
10. What does `/v1/explain` do when no explanation is saved and no LLM is configured?

**Answer key:**
1. Phase 10 on the Windows i7 laptop (it has a GPU), following START HERE S.3: copy the project from the Mac, fresh environment, `python tasks.py test`, `nvidia-smi`, install Ollama, pull a model, set `rag.llm`, generate one engine, then the 7-engine limited set.
2. None: 0 of 24 test-set pairs are distinguishable; test RMSE 14.14-14.90. No winner.
3. 125. Official test RULs reach 145 (11 FD001 and 15 FD003 test engines are above the cap), so top-RUL engines are under-predicted, raw-label test coverage looks short (capped-label coverage is higher for every model), and the cap (about 30% of windows at the ceiling) froze LightGBM's upper quantile heads before the fix.
4. `train_seconds` (it includes laptop sleep).
5. PyTorch, LightGBM and FAISS each load an OpenMP runtime; on macOS two combinations crashed (segmentation faults). `tasks.py` runs each step in its own process; on macOS dense search uses exact numpy instead of FAISS (`dense_backend: auto`), with the same ranking.
6. Local Ollama on the Windows laptop's GPU (S20); model by GPU memory, default `qwen2.5:7b` (ESTIMATE); in `configs/base.yaml` set `rag.llm.provider: ollama` and `rag.llm.model: <model>`.
7. 13 documents, 162 chunks (135 shareable, 27 local-only). The PHM08 paper and the dataset readme are local use only: never commit `data/knowledge_base/raw/` or `processed/chunks_local.jsonl`.
8. All four models retrieve sensor-relevant evidence (sensor_hit@5 0.938-0.968); they differ in which evidence (LightGBM overlaps least with the neural models, 0.63-0.66); the automatic metrics cannot separate them. Missing: the 40 human relevance labels (primary evidence) and real LLM explanations.
9. Whether the reasoning is correct; it checks the schema, that cited chunks exist and were retrieved, that numbers/health state/sensors match the prediction or the evidence, and that no manual-style references are invented.
10. It answers 503 ("no saved explanation and no LLM configured"); `/v1/predict` still works.

---

## 18. Deliverables inventory (files produced in chat; keep them with the repo)

| File | What it is | Where to put it | Status |
|---|---|---|---|
| `CONTEXT.md` | This file (v7) | Project root on the Mac now; travels to Windows inside the project copy (START HERE S.3 step 1); commit it once GitHub exists | Current |
| `EngineIQ_Research_Paper.md` | Mode A research-paper draft with claim-to-source table, placeholder list, reference checklist, reviewer critique and next steps | `docs\paper\` (suggested) | Superseded by the IEEE paper below |
| `docs/paper/EngineIQ_IEEE_paper.tex` / `.pdf` (+ `template.tex`, `tables.py`, `build.py`, `IEEEtran.cls`) | Anonymous two-axis IEEE paper, 6 pages; tables generated from `results/` | In the project | FINISHED 2026-11-10 (no placeholders); open each cited paper before submission |
| `RESULTS.md` | Generated three-axis results (`python tasks.py results`) | Project root | Provisional on Axis 3 |
| `README.md`, `LIMITATIONS.md`, `docs/MODEL_CARD.md`, `tasks.py`, `.github/workflows/ci.yml` | Phase 16 docs and tooling | Project root | Written 2026-11-10; CI never run |
| `reports/phase_9.md`, `phase_10.md`, `phase_11.md`, `phase_12.md`, `phase_14_15.md` | Phase reports | `reports/` | Current |
| `INSTALL_LOG.md` | Everything installed or created, with removal commands | Project root | Current |
| `docs/openapi_v0.3.0.json` | Exported OpenAPI contract of the service (for the future frontend team) | `docs/` | Written 2026-11-10 (job 008) |
| `requirements.lock` | Exact package versions on the Mac (101 packages) | Project root | Written 2026-11-10 (job 008) |
| `prompts/explain_v1.txt` | Versioned explanation prompt (never edit silently; make v2) | `prompts/` | Current |
| `data/knowledge_base/gold_retrieval.jsonl`, `relevance_labels.csv`, `results/phase9/gold_review_pool.csv` | Draft gold set, relevance-label sheet, pooled review sheet (human input needed) | as named | Waiting for the user |
| `data/knowledge_base/authored/*.md` | Sensor reference, project note, six synthesized notes | `data/knowledge_base/authored/` | Waiting for human review |
| `tools/overnight_runner.sh`, `jobs/` | Overnight job runner of 2026-11-10 and its queue/logs | Project root | Finished; delete when unwanted |

---

*End of CONTEXT.md. If you are an LLM reading this: start with START HERE, S.2.*
