# Phases 14-15 report: /v1/explain and the dashboard explanation panel

Date: 2026-11-10 (night). Status: **DONE; tests pass on the Mac** (runner job 007, 05:34 IST: `test_service_explain.py` + `test_service.py` 7 passed; full suite 95 passed). OpenAPI exported to `docs/openapi_v0.3.0.json` (job 008). No language model was called.

## Service (`src/engineiq/service/app.py`, version 0.3.0)

- `POST /v1/explain`, request `{dataset, model, unit_id, seed = 42, use_cache = true}`; response = every `/v1/predict` field plus `explanation {status, summary, findings[{claim, citations}], caveats, citations[{chunk_id, doc_id, title, page, license, source_url}], validator {passed, errors}, llm {provider, model, prompt_version, generated_at, from_cache}}` and `disclaimer` (typed pydantic models: `ExplainRequest`, `ExplainResponse`, `ExplanationOut`, `Citation`, ...).
- Order: (1) cached file `results/phase10/explanations/{dataset}_{model}_{seed}_{unit}.json` if it exists, was not a failure, and its `rul_pred` is within 0.5 cycles of the live prediction (a stale file is ignored); (2) otherwise live generation with `rag.llm` and the file is saved; (3) 503 when no LLM is configured (`provider: replay` or `model: TBD`) or the LLM is unreachable. 404 for an unknown engine (from `/v1/predict`).
- The true RUL is never sent to the LLM.
- Tests: `tests/unit/test_service_explain.py` (cache hit, 503 without cache/LLM, stale and failed caches ignored, `use_cache=false`, 404).

## Dashboard (`src/engineiq/dashboard/app.py`)

- Still calls the API only. New toggle "Also show the evidence-grounded explanation": shows status, validator result, provider/model, from-cache flag, summary, findings with chunk ids, a citations table (chunk, title, page, license), caveats, validator errors and the disclaimer; a 503 is shown as an information message and the prediction stays visible.
- Presentation-day demo mode = pre-generate explanations on Windows (Phase 10), copy `results/phase10/explanations/` to the demo machine; the API serves them from cache with no LLM running.

## Left

- Open the dashboard once by hand to check the layout (`uvicorn engineiq.service.app:app --port 8000` and `streamlit run src/engineiq/dashboard/app.py`).
- DONE: OpenAPI export `docs/openapi_v0.3.0.json` (job 008). Re-export after any API change and bump the service version.
