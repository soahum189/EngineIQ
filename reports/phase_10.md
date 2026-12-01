# Phase 10 report: explanation generation and validator

Status: **DONE for GRU (seed 42) with `qwen2.5:7b` via Ollama on CPU (`explain_v4`); human spot-check pending.**

## What exists

| File | What it does |
|---|---|
| `prompts/explain_v1.txt` .. `explain_v4.txt` | Versioned prompts (active: `explain_v4.txt` in `configs/base.yaml`). Rules: evidence only, cite full chunk ids, `insufficient_evidence` when unsupported, no manual/regulator references, copy RUL, interval, and health-state word exactly, occlusion is not a physical cause, no per-engine FD003 fault claims, JSON only |
| `src/engineiq/rag/prompts.py` | Loads the prompt; version id = file stem + first 12 hex of its sha256; renders the prediction facts and numbered evidence. The true RUL is never put in the prompt |
| `src/engineiq/rag/llm.py` | `OllamaClient`, `OpenAICompatibleClient` (key from the env var in `rag.llm.api_key_env`), `ReplayClient`; `make_client` refuses a real provider while `rag.llm.model` is `TBD` |
| `src/engineiq/rag/validate.py` | Rules R1-R6 (schema, cited ids exist, cited ids retrieved, citations per finding, numbers/health state/sensors match the prediction or the evidence, no manual-style references) |
| `src/engineiq/rag/generate.py` | retrieve -> prompt -> LLM -> validate; one regeneration with the errors; else `status: unavailable` + `results/phase10/failures.jsonl`; disclaimer always added by code (R7); saves `results/phase10/explanations/{dataset}_{model}_{seed}_{unit}.json`. CLI `python -m engineiq.rag.generate --dataset FD001 --model gru --units 34` |
| `tests/unit/test_rag_phase10.py` | Unit tests, no network (httpx mock transport for both HTTP clients) |
| `configs/base.yaml` `rag.llm` | provider `ollama`, model `qwen2.5:7b`, temperature 0.0, max_tokens 400, prompt `prompts/explain_v4.txt` |

## Prompt iteration history and validation results

- `explain_v1@b68dc3072d0f`: failed R5 (wrote the engine number in the summary).
- `explain_v2@5c4817d50ee4`: failed R2 (cited bare chunk numbers instead of full chunk ids).
- `explain_v3@9a5c89f0a2bd`: 5 of 7 passed (failures had missing or wrong health-state wording).
- `explain_v4@eeccb2bc63ac`: updated rule 5 so the summary copies predicted RUL, interval, and the health-state word verbatim.
  - **10 unseen test engines** (list fixed before the run: FD001 units 10, 20, 50, 70, 90; FD003 units 10, 30, 60, 75, 95): **10 of 10 passed validation** (9 on the first attempt; FD001 unit 50 passed on the retry).
  - **Tuned-on rerun (first 7 engines, not independent):** **6 of 7 passed** (FD003 unit 54 failed with R2 and R5 errors). The saved `FD003_gru_42_54.json` file is the earlier `v3` passing version (restored from `phase10_v3_backup`).
  - **17 explanations** are saved in `results/phase10/explanations/`. Note: the aggregate `pass_rate` (0.6296) in `results/phase10/summary.json` mixes debug-era failures (prompts v1-v3 and Ollama-down errors) into its denominator and must not be reported as the v4 pass rate.

## Limitations and pending human review

- **Single model, single seed, single 7B LLM on CPU:** Phase 10 saved runs cover GRU seed 42 only, with `qwen2.5:7b` on CPU (about 30-120s per generation), and prompt `v4` was tuned on observed failures from the first 7 engines.
- **Validation is not reasoning verification:** passing R1-R7 proves citation existence and number/health-state matching, not that the causal reasoning is sound.
- **Pending human spot-check:** `results/phase10/spot_check.csv` (`reasoning_acceptable`, `notes`) must be completed by the human reviewer.
