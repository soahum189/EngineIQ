# EngineIQ

Explainable remaining-useful-life (RUL) prediction for simulated aircraft turbofan engines (NASA C-MAPSS FD001 and FD003): four models (LSTM, GRU, CNN-LSTM, LightGBM), calibrated 90% intervals, sensor attribution, health states, and evidence-grounded explanations with retrieval-augmented generation (RAG), compared on three axes: accuracy, uncertainty and RAG compatibility.

**Research prototype on simulated data. Not certified for aviation maintenance decisions.** Read `LIMITATIONS.md`.

- Results: `RESULTS.md` (generated, no hand-typed numbers)
- Full project state, history and next steps: `CONTEXT.md` (start there)
- Model card: `docs/MODEL_CARD.md`; per-phase reports: `reports/`

## Setup (Python 3.13)

macOS / Linux:
```
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```
Windows (PowerShell):
```
py -3.13 -m venv .venv; .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```
Raw data (not in the repo): download the C-MAPSS zip from the PHM Society mirror (see `CONTEXT.md`, section 5.1) into `data/raw/` and check it against `data/raw/CHECKSUMS.txt`.

## Common tasks

```
python tasks.py --list        # everything available
python tasks.py test          # unit tests
python tasks.py serve         # API on http://127.0.0.1:8000 (docs at /docs)
python tasks.py dashboard     # Streamlit UI (alias: python tasks.py ui)
python tasks.py ui-check      # verify all UI source files are readable
python tasks.py results       # regenerate RESULTS.md from results/
```

## How to run everything (Windows cmd)

Open a **cmd** terminal in the project root (`C:\Users\SOAHUM\OneDrive\Desktop\engineiq`) and run these commands in **every** new terminal:

```bat
.venv\Scripts\activate.bat
set PYTHONUTF8=1
```

1. **Terminal 1 — Start Ollama (needed only for live LLM explanations):**
   ```bat
   ollama serve
   ```
   Make sure `qwen2.5:7b` is pulled (`ollama list`). One live CPU generation takes about 30 to 120 seconds.

2. **Terminal 2 — Start the FastAPI backend:**
   ```bat
   .venv\Scripts\activate.bat
   set PYTHONUTF8=1
   python tasks.py serve
   ```

3. **Terminal 3 — Start the Streamlit UI:**
   ```bat
   .venv\Scripts\activate.bat
   set PYTHONUTF8=1
   python tasks.py dashboard
   ```
   (Or `python tasks.py ui`.) Open the printed local URL (`http://localhost:8501`).

4. **Verification and tests:**
   ```bat
   .venv\Scripts\activate.bat
   set PYTHONUTF8=1
   python tasks.py ui-check
   python tasks.py test
   python tasks.py results
   ```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (`.gitignore` automatically excludes `data/raw/`, `models_store/`, `data/knowledge_base/raw/`, and `chunks_local.jsonl`).
2. In [Streamlit Community Cloud](https://share.streamlit.io/), click **Create app** and set:
   - **Repository:** your GitHub repo (`main` branch)
   - **Main file path:** `src/engineiq/dashboard/app.py`
   - **Python version (Advanced settings):** `3.13`
3. Streamlit Cloud installs `requirements.txt` and runs all 11 dashboard pages directly from the committed `results/` artifacts and the 135 shareable KB chunks (`data/knowledge_base/processed/chunks.jsonl`). Live Ollama generation and live FastAPI `/v1/predict` require a local machine with raw data and model checkpoints; the **Explanations** page automatically falls back to saved predictions and the 17 saved Phase 10 explanations.

## API

`POST /v1/predict` `{dataset, model, unit_id, seed}` -> RUL, 90% interval, health state, top sensors.
`POST /v1/explain` `{dataset, model, unit_id, seed, use_cache}` -> the same plus a validated explanation with citations, or 503 when no saved explanation exists and no LLM is configured (`rag.llm` in `configs/base.yaml`).
