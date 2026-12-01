# Install and cleanup log

Everything installed or created for EngineIQ on this Mac since 2026-11-10, and how to remove it.
Run the commands in Terminal. Deleting is permanent (no Trash), so read each line first.

## 1. On your Mac (installed by you, with commands from Claude)

| What | Where | Size | How to remove |
|---|---|---|---|
| Project virtual environment (Python 3.13 + all packages: torch, lightgbm, fastapi, streamlit, pymupdf, rank_bm25, pytest and their dependencies) | `~/Desktop/engineiq/.venv` | about 1.4 GB | `deactivate` (if active), then `rm -rf ~/Desktop/engineiq/.venv` |
| Editable-install metadata (rewritten by `pip install -e`) | `~/Desktop/engineiq/src/engineiq.egg-info` | small | `rm -rf ~/Desktop/engineiq/src/engineiq.egg-info` (it existed before, from Windows; pip recreates it on the next install) |
| pip's download cache (copies of the wheels pip downloaded) | `~/Library/Caches/pip` | check with `du -sh ~/Library/Caches/pip` | `pip cache purge` or `rm -rf ~/Library/Caches/pip` |
| Homebrew Python 3.13 (only if you installed it for this project; it was already at `/opt/homebrew/Cellar/python@3.13/3.13.18` when the venv was made) | `/opt/homebrew` | about 100 MB | `brew uninstall python@3.13` (other tools may use it; check first with `brew uses --installed python@3.13`) |
| Python bytecode caches | `__pycache__` folders under `src/` and `tests/` | small | `find ~/Desktop/engineiq -name __pycache__ -not -path "*/.venv/*" -prune -exec rm -rf {} +` |

The PDFs from the three `curl` commands (if you ran them) are in `data/knowledge_base/raw/`; they are project data, not installs.

## 2. Inside Claude's workspace on this Mac (not in your project folder)

Claude worked in a separate Linux workspace that the Claude desktop app runs on this Mac. Nothing there touches your system Python or Homebrew. It is deleted when this Claude session ends; until then it uses disk space:

| What | Size |
|---|---|
| `uv` tool and its downloaded Python 3.13.18 | about 120 MB |
| Test environment `venvs/eiq` (numpy, pandas, pydantic, pytest, scikit-learn, lightgbm, pymupdf, rank_bm25, ruff, faiss-cpu, httpx, mypy, pandas-stubs, types-PyYAML (added 2026-11-10 night and afternoon), parts of torch dependencies) | about 540 MB |
| uv download cache (includes a partly downloaded PyTorch, stopped) | about 3.2 GB |
| Scratch files in its `/tmp` | small |

Ask Claude "delete your workspace installs" to remove them before the session ends.

## 3. Files Claude created or changed in the project folder

These are project work, not installs; keep them unless you want to undo the session.

- Created: `CONTEXT.md` (v5), `.gitignore`, `.env.example`, `INSTALL_LOG.md` (this file)
- Created: `docs/paper/` (EngineIQ_IEEE_paper.tex, .pdf, IEEEtran.cls, template.tex, tables.py, build.py), `docs/KB_TAGGING_RULES.md`
- Created: `src/engineiq/rag/` (__init__, schema, sources, ingest, chunking, tagging, build_kb), `src/engineiq/evaluation/paper_stats.py`, `src/engineiq/evaluation/lgbm_quantile_check.py`, `tests/unit/test_rag_phase8.py`
- Created: `data/knowledge_base/` (SOURCES.md, authored/, processed/, index/, raw/phm08_damage_propagation.pdf = a copy of the PDF in data/raw)
- Created: `results/paper/*.csv`, `results/phase8/*.json`, `reports/phase_8.md`
- Changed: `pyproject.toml` (added fastapi, uvicorn, httpx, streamlit, requests, pymupdf, rank_bm25), `configs/base.yaml` (added a `rag:` section), `src/engineiq/config.py` (optional `rag` field), `reports/BLOCKERS.md` (new rows)
- Night of 2026-11-10 (Phase 9, while you were away):
  - Created: `src/engineiq/rag/` embed.py, index.py, retrieve.py, query_builder.py, eval_retrieval.py, sensor_trends.py; `tests/unit/test_rag_phase9.py`
  - Created: six synthesized notes `data/knowledge_base/authored/note_*.md`; `data/knowledge_base/gold_retrieval.jsonl` (draft, 20 queries); `data/knowledge_base/raw/cmapss_readme.txt` (UTF-8 copy of data/raw/readme.txt)
  - Created: `data/knowledge_base/index/` (embeddings.npy, meta.json; a smoke index from the test embedder until you build the real one), `results/phase8/sensor_trends.csv`, `results/phase8/sensor_change_by_engine.csv`, `results/phase9/`, `reports/phase_9.md`
  - Changed: `pyproject.toml` (added faiss-cpu, sentence-transformers), `configs/base.yaml` (embedding model and retrieval settings), `src/engineiq/rag/ingest.py` (drops references and acknowledgements at the end of PDFs), `data/knowledge_base/SOURCES.md` (7 new rows), `tests/unit/test_rag_phase8.py` (2 new tests)
  - Installed on your Mac by your command at about 02:12 on 2026-11-10 (`pip install -e ".[dev]"`): faiss-cpu 1.15.1, sentence-transformers 6.2.0 and what they pulled in (transformers, tokenizers, huggingface-hub, hf-xet, httpx2, httpcore2, truststore, safetensors, regex, tqdm, typer, rich, markdown-it-py, mdurl, shellingham). Remove with `pip uninstall faiss-cpu sentence-transformers transformers tokenizers huggingface-hub hf-xet httpx2 httpcore2 truststore safetensors regex tqdm typer rich markdown-it-py mdurl shellingham` (or delete `.venv` entirely). The embedding model (about 133 MB) is in `~/.cache/huggingface/hub/models--BAAI--bge-small-en-v1.5`: delete that folder to remove it.
- Ollama + qwen2.5:3b on the Mac: not installed as of 05:33 on 2026-11-10 (runner job 005 found no `ollama` command; Phase 10 moved to Windows). If you installed it later anyway: `brew services stop ollama && brew uninstall ollama && rm -rf ~/.ollama`. On Windows, Ollama will be installed for Phase 10 (uninstall from Windows Settings > Apps; models live in `%USERPROFILE%\.ollama`).
- Files added later that night: `src/engineiq/rag/` prompts.py, llm.py, validate.py, generate.py, phase10_summary.py, axis3.py, eval_relevance.py; `src/engineiq/evaluation/three_axis.py`; `prompts/explain_v1.txt`; tests test_rag_phase10/11, test_phase12, test_service_explain; `RESULTS.md`, `README.md`, `LIMITATIONS.md`, `docs/MODEL_CARD.md`, `tasks.py`, `.github/workflows/ci.yml`; `reports/phase_10.md`, `phase_11.md`, `phase_12.md`, `phase_14_15.md`; `results/phase11/`, `results/phase12/`; `data/knowledge_base/relevance_labels.csv`. Changed: `src/engineiq/service/app.py` (/v1/explain), `src/engineiq/dashboard/app.py` (explanation panel), `configs/base.yaml` (rag.llm, dense_backend).
- Afternoon of 2026-11-10 (no installs on your Mac): type-checker fixes in `src/engineiq/rag/` (generate, example_retrievals, eval_retrieval, axis3, retrieve, ingest, chunking, sources, phase10_summary) and `src/engineiq/evaluation/three_axis.py`; `CONTEXT.md` v7; updates to `LIMITATIONS.md`, `reports/BLOCKERS.md`, `reports/phase_11.md`, `reports/phase_14_15.md`; the unrun job 009 parked in `jobs/done/`.
- Overnight runner (2026-11-10): `tools/overnight_runner.sh` and the `jobs/` folder (queue, logs, heartbeat). Nothing is installed. Stop it with Ctrl+C in its Terminal window; delete `jobs/` and `tools/overnight_runner.sh` when no longer needed.
- Deleted: one temporary file Claude created by mistake (`results_phase8_stdout.tmp`), with your permission
