"""EngineIQ service. Run: uvicorn engineiq.service.app:app --port 8000

Endpoints: /v1/health, /v1/engines, /v1/predict, /v1/explain (Phase 14).
/v1/explain serves a saved, validated explanation when one exists for this exact
prediction (cache first; the presentation-day fallback), otherwise generates one
with the configured LLM (rag.llm), or answers 503 when no LLM is configured or
reachable. The prediction itself is always available from /v1/predict."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from engineiq.config import load_settings
from engineiq.evaluation.conformal import conformal_q
from engineiq.evaluation.health import classify

Dataset = Literal["FD001", "FD003"]
ModelName = Literal["lstm", "gru", "cnn_lstm", "lightgbm"]
LEVEL = 0.90
TAG = int(round(LEVEL * 100))

app = FastAPI(title="EngineIQ", version="0.4.0")

_cors_origins = [
    o.strip()
    for o in os.environ.get("ENGINEIQ_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["*"],
)


class PredictRequest(BaseModel):
    dataset: Dataset
    model: ModelName = "gru"
    unit_id: int
    seed: int = 42


class SensorEffect(BaseModel):
    feature: str
    kind: str
    delta_cycles: float


class PredictResponse(BaseModel):
    dataset: str
    model: str
    seed: int
    unit_id: int
    rul_pred: float
    interval_level: float
    rul_lo: float
    rul_hi: float
    health_state: str
    top_sensors: list[SensorEffect]
    official_true_rul: float
    notes: list[str]


class ExplainRequest(PredictRequest):
    use_cache: bool = True


class Citation(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    page: int | None = None
    license: str
    source_url: str


class FindingOut(BaseModel):
    claim: str
    citations: list[str]


class ValidatorOut(BaseModel):
    passed: bool
    errors: list[str] = Field(default_factory=list)
    attempts: int | None = None


class LLMInfo(BaseModel):
    provider: str
    model: str
    prompt_version: str | None = None
    generated_at: str | None = None
    from_cache: bool
    latency_s: float | None = None


class RetrievedChunkOut(BaseModel):
    chunk_id: str
    score: float
    dense_rank: int | None = None
    bm25_rank: int | None = None


class ExplanationOut(BaseModel):
    status: Literal["ok", "insufficient_evidence", "unavailable"]
    summary: str | None
    findings: list[FindingOut]
    caveats: list[str]
    citations: list[Citation]
    validator: ValidatorOut
    llm: LLMInfo
    retrieved: list[RetrievedChunkOut] = Field(default_factory=list)
    queries: list[str] = Field(default_factory=list)


class ExplainResponse(PredictResponse):
    explanation: ExplanationOut
    disclaimer: str


def _kind(feat: str) -> str:
    return "operating_setting" if feat.startswith("op") else "sensor"


@lru_cache(maxsize=None)
def _cfg():
    return load_settings()


@lru_cache(maxsize=None)
def _prep(ds: str):
    from engineiq.data.prepare import prepare_dataset

    return prepare_dataset(ds, _cfg(), save=False)


@lru_cache(maxsize=None)
def _predict_fn(ds: str, model: str, seed: int):
    from engineiq.evaluation.run_attribution import _predictor

    try:
        return _predictor(_cfg(), ds, model, seed, len(_prep(ds).features))
    except FileNotFoundError:
        raise HTTPException(404, f"No trained model for {ds}/{model}/seed {seed}")


def _live_model_available(ds: str, model: str, seed: int) -> bool:
    cfg = _cfg()
    raw_dir = Path(cfg.paths["raw"] if isinstance(cfg.paths, dict) else cfg.paths.raw)
    models_dir = Path(cfg.paths["models"] if isinstance(cfg.paths, dict) else cfg.paths.models)
    weight_file = "model.joblib" if model == "lightgbm" else "model.pt"
    return (raw_dir / f"test_{ds}.txt").exists() and (models_dir / ds / model / str(seed) / weight_file).exists()


@lru_cache(maxsize=None)
def _truth_npz(ds: str):
    p = Path(_cfg().paths.results) / "phase5" / "predictions" / f"truth_{ds}.npz"
    if not p.exists():
        raise HTTPException(404, f"No truth archive for {ds}")
    return np.load(p)


@lru_cache(maxsize=None)
def _phase5_preds(ds: str, model: str, seed: int):
    p = Path(_cfg().paths.results) / "phase5" / "predictions" / f"{ds}_{model}_{seed}.npz"
    if not p.exists():
        raise HTTPException(404, f"No Phase 5 predictions for {ds}/{model}/seed {seed}")
    return np.load(p)


@lru_cache(maxsize=1)
def _local_examples_df():
    import pandas as pd

    p = Path(_cfg().paths.results) / "phase7" / "local_examples.csv"
    return pd.read_csv(p) if p.exists() else None


def _precomputed_top_sensors(ds: str, model: str, seed: int, unit_id: int) -> list[SensorEffect]:
    cache = _explanation_dir() / f"{ds}_{model}_{seed}_{unit_id}.json"
    if cache.exists():
        rec = json.loads(cache.read_text(encoding="utf-8"))
        saved = rec.get("top_sensors") or []
        if saved:
            return [SensorEffect(feature=s["feature"], kind=s["kind"], delta_cycles=float(s["delta_cycles"])) for s in saved]
    df = _local_examples_df()
    if df is not None:
        sub = df[
            (df["dataset"] == ds)
            & (df["model"] == model)
            & (df["seed"] == seed)
            & (df["test_unit"] == unit_id)
        ].sort_values("rank")
        if not sub.empty:
            k = int(_cfg().attribution.get("top_k", 3))
            top = sub[sub["in_top_k"].astype(bool)] if "in_top_k" in sub.columns else sub.head(k)
            if top.empty:
                top = sub.head(k)
            return [
                SensorEffect(feature=str(r["feature"]), kind=str(r["kind"]), delta_cycles=float(r["delta_cycles"]))
                for _, r in top.iterrows()
            ]
    return []


@lru_cache(maxsize=None)
def _intervals(ds: str, model: str, seed: int):
    """Saved Phase 6 raw intervals plus the conformal widening q (all validation engines)."""
    out = Path(_cfg().paths.results)
    try:
        z = np.load(out / "phase6" / "predictions" / f"{ds}_{model}_{seed}.npz")
        t = np.load(out / "phase5" / "predictions" / f"truth_{ds}.npz")
    except FileNotFoundError:
        raise HTTPException(404, f"No Phase 6 intervals for {ds}/{model}/seed {seed}")
    q = conformal_q(z[f"lo_val_{TAG}"], z[f"hi_val_{TAG}"], t["y_val"], LEVEL)
    return (z[f"lo_test_{TAG}"], z[f"hi_test_{TAG}"], np.asarray(t["test_units"]), q)


@app.get("/v1/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/v1/engines")
def engines(dataset: Dataset) -> dict:
    cfg = _cfg()
    raw_dir = Path(cfg.paths["raw"] if isinstance(cfg.paths, dict) else cfg.paths.raw)
    if (raw_dir / f"test_{dataset}.txt").exists():
        return {"dataset": dataset, "unit_ids": [int(u) for u in _prep(dataset).test_units]}
    units = np.asarray(_truth_npz(dataset)["test_units"])
    return {"dataset": dataset, "unit_ids": [int(u) for u in units]}


@app.post("/v1/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    notes = [
        "Interval: saved Phase 6 interval (MC Dropout for neural models, quantile heads "
        "for LightGBM) widened by a split-conformal correction fitted on validation engines. "
        "On the official test set 90% intervals covered about 77-89% (see Phase 6 report).",
        "Predictions are capped at 125 by design; true RUL can exceed it, and the upper "
        "bound is deliberately not clipped.",
        "Top sensors: delta = occluded minus original prediction "
        "(negative = the sensor was pushing RUL up).",
        "Research prototype on simulated C-MAPSS data. Not certified for aviation maintenance decisions.",
    ]
    if _live_model_available(req.dataset, req.model, req.seed):
        from engineiq.evaluation.attribution import occlusion

        p = _prep(req.dataset)
        idx = np.where(np.asarray(p.test_units) == req.unit_id)[0]
        if len(idx) == 0:
            raise HTTPException(404, f"Unknown test engine {req.unit_id} in {req.dataset}")
        i = int(idx[0])
        fn = _predict_fn(req.dataset, req.model, req.seed)
        window = p.X_test[i]
        train_mean = p.X_train.mean(axis=(0, 1))
        pred, _, top = occlusion(fn, window, train_mean, list(p.features),
                                 int(_cfg().attribution["top_k"]))
        top_sensors = [SensorEffect(feature=f, kind=_kind(f), delta_cycles=d) for f, d in top]
        true_rul = float(np.asarray(p.y_test_raw)[i])
    else:
        t = _truth_npz(req.dataset)
        t_units = np.asarray(t["test_units"])
        idx = np.where(t_units == req.unit_id)[0]
        if len(idx) == 0:
            raise HTTPException(404, f"Unknown test engine {req.unit_id} in {req.dataset}")
        i = int(idx[0])
        p5 = _phase5_preds(req.dataset, req.model, req.seed)
        pred = float(np.asarray(p5["test"])[i])
        true_rul = float(np.asarray(t["y_test_raw"])[i])
        top_sensors = _precomputed_top_sensors(req.dataset, req.model, req.seed, req.unit_id)
        if not top_sensors:
            notes.append(
                "Precomputed cloud mode: trained weights and raw C-MAPSS files are not bundled in "
                "this container, so per-window live occlusion is unavailable for non-featured engines. "
                "Global permutation importance remains available under Attribution."
            )

    lo_t, hi_t, units, q = _intervals(req.dataset, req.model, req.seed)
    j = int(np.where(units == req.unit_id)[0][0])
    lo = max(0.0, float(lo_t[j]) - q)
    hi = float(hi_t[j]) + q
    lo, hi = min(lo, pred), max(hi, pred)  # displayed interval must contain the displayed prediction
    return PredictResponse(
        dataset=req.dataset, model=req.model, seed=req.seed, unit_id=req.unit_id,
        rul_pred=pred, interval_level=LEVEL, rul_lo=lo, rul_hi=hi,
        health_state=str(classify(pred)),
        top_sensors=top_sensors,
        official_true_rul=true_rul,
        notes=notes,
    )


# ---------------------------------------------------------------- /v1/explain (Phase 14)
def _explanation_dir() -> Path:
    return Path(_cfg().paths.results) / "phase10" / "explanations"


_CLOUD_PRESETS: tuple[tuple[str, str, str], ...] = (
    ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "meta-llama/llama-3.3-70b-instruct:free"),
    ("OPENAI_API_KEY", "https://api.openai.com/v1", "gpt-4o-mini"),
)


def _effective_llm_cfg() -> dict:
    llm = dict(_cfg().rag.get("llm", {}))
    provider = os.environ.get("ENGINEIQ_LLM_PROVIDER", "").strip()
    base_url = os.environ.get("ENGINEIQ_LLM_BASE_URL", "").strip()
    model = os.environ.get("ENGINEIQ_LLM_MODEL", "").strip()
    json_mode = os.environ.get("ENGINEIQ_LLM_JSON_MODE", "").strip().lower()

    if provider or base_url or model or os.environ.get("ENGINEIQ_LLM_KEY", "").strip():
        if provider:
            llm["provider"] = provider
        elif os.environ.get("ENGINEIQ_LLM_KEY", "").strip() or (
            base_url and not base_url.startswith("http://127.0.0.1:11434")
        ):
            llm["provider"] = "openai_compatible"
        if base_url:
            llm["base_url"] = base_url
        if model:
            llm["model"] = model
        if json_mode in ("0", "false", "no"):
            llm["json_mode"] = False
        elif json_mode in ("1", "true", "yes"):
            llm["json_mode"] = True
        return llm

    for env_name, default_url, default_model in _CLOUD_PRESETS:
        if os.environ.get(env_name, "").strip():
            llm["provider"] = "openai_compatible"
            llm["api_key_env"] = env_name
            llm["base_url"] = default_url
            llm["model"] = default_model
            return llm
    return llm


def _llm_configured() -> bool:
    llm = _effective_llm_cfg()
    provider = str(llm.get("provider", "replay"))
    model = str(llm.get("model", "TBD"))
    if provider == "replay" or model in ("", "TBD"):
        return False
    # In Railway cloud containers, un-overridden localhost Ollama cannot be reached.
    if os.environ.get("RAILWAY_ENVIRONMENT") and provider == "ollama":
        url = str(llm.get("base_url", ""))
        if "127.0.0.1" in url or "localhost" in url:
            return False
    return True


@lru_cache(maxsize=1)
def _rag_parts():
    """Retriever, LLM client, prompt and sensor info, loaded once on first use."""
    from engineiq.rag.llm import make_client
    from engineiq.rag.prompts import load_prompt
    from engineiq.rag.query_builder import load_sensor_info
    from engineiq.rag.retrieve import load_retriever

    rag = _cfg().rag
    llm = _effective_llm_cfg()
    kb_dir = Path(rag["kb_dir"])
    include_local = (kb_dir / "processed" / "chunks_local.jsonl").exists()
    try:
        retriever = load_retriever(rag, "model", include_local=include_local)
    except (FileNotFoundError, ImportError, ModuleNotFoundError, ValueError):
        retriever = load_retriever(rag, None, include_local=include_local)
    return (
        retriever,
        make_client(llm),
        load_prompt(llm.get("prompt_file", "prompts/explain_v1.txt")),
        load_sensor_info(kb_dir / "authored" / "sensor_reference.md"),
    )


def _to_response(pred: PredictResponse, rec: dict, from_cache: bool) -> ExplainResponse:
    llm = rec.get("llm", {})
    exp = ExplanationOut(
        status=rec["status"], summary=rec.get("summary"),
        findings=[FindingOut(**f) for f in rec.get("findings", [])], caveats=rec.get("caveats", []),
        citations=[Citation(**c) for c in rec.get("citations", [])],
        validator=ValidatorOut(passed=rec["validator"]["passed"], errors=rec["validator"]["errors"],
                               attempts=rec["validator"].get("attempts")),
        llm=LLMInfo(provider=llm.get("provider", "unknown"), model=llm.get("model", ""),
                    prompt_version=llm.get("prompt_version"), generated_at=llm.get("generated_at"),
                    from_cache=from_cache, latency_s=llm.get("latency_s")),
        retrieved=[RetrievedChunkOut(**r) for r in rec.get("retrieved", [])],
        queries=rec.get("queries", []))
    return ExplainResponse(**pred.model_dump(), explanation=exp, disclaimer=rec["disclaimer"])


@app.post("/v1/explain", response_model=ExplainResponse)
def explain_endpoint(req: ExplainRequest) -> ExplainResponse:
    pred = predict(PredictRequest(**req.model_dump(exclude={"use_cache"})))
    cache = _explanation_dir() / f"{req.dataset}_{req.model}_{req.seed}_{req.unit_id}.json"
    if req.use_cache and cache.exists():
        rec = json.loads(cache.read_text(encoding="utf-8"))
        # serve only if it was made for this exact prediction (same model state)
        if abs(float(rec["rul_pred"]) - pred.rul_pred) <= 0.5 and rec.get("status") != "unavailable":
            return _to_response(pred, rec, from_cache=True)
    if not _llm_configured():
        raise HTTPException(
            503,
            "No saved explanation for this prediction and no online LLM configured "
            "(set GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, OPENAI_API_KEY, or "
            "ENGINEIQ_LLM_PROVIDER + ENGINEIQ_LLM_KEY, or run local Ollama). /v1/predict still works.",
        )
    from engineiq.rag.generate import explain, save

    retriever, client, prompt, sensors = _rag_parts()
    rag = _cfg().rag
    llm = _effective_llm_cfg()
    mode = "rrf" if retriever.has_dense else "bm25"
    payload = pred.model_dump()
    payload.pop("official_true_rul", None)  # ground truth never goes to the LLM
    rec = explain(payload, retriever, client, prompt, sensors, int(rag["retrieval"]["top_k"]),
                  mode, float(llm.get("temperature", 0.0)), int(llm.get("max_tokens", 400)),
                  Path(_cfg().paths.results) / "phase10" / "failures.jsonl")
    if rec["status"] == "unavailable" and any(e.startswith("LLM error") for e in rec["validator"]["errors"]):
        raise HTTPException(503, f"LLM unreachable: {rec['validator']['errors'][0]}")
    if rec["status"] != "unavailable":
        save(_cfg().paths.results, rec)
    return _to_response(pred, rec, from_cache=False)


@lru_cache(maxsize=1)
def _kb_chunks():
    from engineiq.rag.index import load_chunks

    return load_chunks(_cfg().rag["kb_dir"])


@app.get("/v1/explanations")
def list_explanations() -> dict:
    exp_dir = _explanation_dir()
    if not exp_dir.exists():
        return {"items": []}
    items = []
    for p in sorted(exp_dir.glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        llm = rec.get("llm", {})
        items.append({
            "file": p.name,
            "dataset": rec.get("dataset"),
            "model": rec.get("model"),
            "seed": rec.get("seed"),
            "unit_id": rec.get("unit_id"),
            "status": rec.get("status"),
            "prompt_version": llm.get("prompt_version"),
            "validator_passed": rec.get("validator", {}).get("passed"),
            "rul_pred": rec.get("rul_pred"),
        })
    return {"items": items}


@app.get("/v1/explanations/{dataset}/{model}/{seed}/{unit_id}", response_model=ExplainResponse)
def get_saved_explanation(dataset: Dataset, model: ModelName, seed: int, unit_id: int) -> ExplainResponse:
    cache = _explanation_dir() / f"{dataset}_{model}_{seed}_{unit_id}.json"
    if not cache.exists():
        raise HTTPException(404, f"No saved explanation for {dataset}/{model}/seed {seed}/unit {unit_id}")
    pred = predict(PredictRequest(dataset=dataset, model=model, unit_id=unit_id, seed=seed))
    rec = json.loads(cache.read_text(encoding="utf-8"))
    return _to_response(pred, rec, from_cache=True)


@app.get("/v1/chunks")
def list_chunks(q: str | None = None, doc_id: str | None = None) -> dict:
    try:
        chunks = _kb_chunks()
    except FileNotFoundError as e:
        raise HTTPException(404, str(e)) from e
    ql = q.strip().lower() if q else ""
    out = []
    for c in chunks:
        if doc_id and c.doc_id != doc_id:
            continue
        if ql and ql not in c.text.lower() and ql not in c.title.lower() and ql not in c.chunk_id.lower():
            continue
        out.append(c.model_dump())
    return {"count": len(out), "chunks": out}


@app.get("/v1/chunks/{chunk_id}")
def get_chunk(chunk_id: str) -> dict:
    try:
        chunks = _kb_chunks()
    except FileNotFoundError as e:
        raise HTTPException(404, str(e)) from e
    for c in chunks:
        if c.chunk_id == chunk_id:
            return c.model_dump()
    raise HTTPException(404, f"Unknown chunk_id: {chunk_id}")


from engineiq.service import results_store as store  # noqa: E402
from engineiq.service.routes_results import router as results_router  # noqa: E402

app.include_router(results_router)

_FRONTEND_DIST = store._repo_root() / "frontend" / "dist"
if not _FRONTEND_DIST.exists():
    _FRONTEND_DIST = Path.cwd() / "frontend" / "dist"
if (_FRONTEND_DIST / "assets").exists():
    app.mount("/app/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="frontend_assets")


@app.get("/", include_in_schema=False)
def root_redirect() -> RedirectResponse:
    return RedirectResponse(url="/app/" if _FRONTEND_DIST.exists() else "/docs")


@app.get("/app", include_in_schema=False)
@app.get("/app/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str = "") -> FileResponse:
    if not _FRONTEND_DIST.exists():
        raise HTTPException(404, "Frontend build not found (run `npm run build` inside frontend/).")
    if full_path and ".." not in full_path:
        candidate = _FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
    index_file = _FRONTEND_DIST / "index.html"
    if not index_file.exists():
        raise HTTPException(404, "Frontend index.html missing.")
    return FileResponse(index_file)
