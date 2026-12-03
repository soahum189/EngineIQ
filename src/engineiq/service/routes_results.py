"""FastAPI router for EngineIQ Results API v0.4.0 (Section 5.2 & 5.3)."""
from __future__ import annotations

from typing import Literal, TypeVar

from fastapi import APIRouter, Query, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

from engineiq.service import results_store as store

router = APIRouter(tags=["results"])

_T = TypeVar("_T", bound=BaseModel)


def _with_static_cache(response: Response, request: Request, payload: _T) -> _T:
    tag = store.compute_etag(f"{payload.model_dump_json()}|{request.url.query}".encode("utf-8"))
    response.headers["ETag"] = tag
    response.headers["Cache-Control"] = "public, max-age=60"
    return payload


def _no_store(response: Response, payload: _T) -> _T:
    response.headers["Cache-Control"] = "no-store"
    return payload


@router.get("/v1/meta", response_model=store.MetaResponse)
def read_meta(request: Request, response: Response) -> store.MetaResponse:
    return _with_static_cache(response, request, store.get_meta())


@router.get("/v1/results/overview", response_model=store.OverviewResponse)
def read_overview(request: Request, response: Response) -> store.OverviewResponse:
    return _with_static_cache(response, request, store.get_overview())


@router.get("/v1/results/report", response_model=store.ReportResponse)
def read_report(request: Request, response: Response) -> store.ReportResponse:
    return _with_static_cache(response, request, store.get_report())


@router.get("/v1/results/accuracy", response_model=store.AccuracyResponse)
def read_accuracy(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    label: str | None = Query(default=None, description="raw or capped"),
) -> store.AccuracyResponse:
    ds = dataset or None
    lbl = label or None
    return _with_static_cache(response, request, store.get_accuracy(ds, lbl))


@router.get("/v1/results/accuracy/pairwise", response_model=store.PairwiseResponse)
def read_accuracy_pairwise(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    split: str | None = Query(default=None, description="val, test_raw, or test_capped"),
) -> store.PairwiseResponse:
    return _with_static_cache(response, request, store.get_pairwise(dataset or None, split or None))


@router.get("/v1/results/predictions/{dataset}/{model}/{seed}", response_model=store.PredictionsResponse)
def read_predictions(
    dataset: str,
    model: str,
    seed: int,
    request: Request,
    response: Response,
    split: Literal["val", "test"] = Query(default="test"),
    max_points: int = Query(default=5000, ge=50, le=5000),
) -> store.PredictionsResponse:
    return _with_static_cache(response, request, store.get_predictions(dataset, model, seed, split, max_points))


@router.get("/v1/results/worst-engines", response_model=store.WorstEnginesResponse)
def read_worst_engines(
    request: Request, response: Response, dataset: str | None = Query(default=None)
) -> store.WorstEnginesResponse:
    return _with_static_cache(response, request, store.get_worst_engines(dataset or None))


@router.get("/v1/results/uncertainty", response_model=store.UncertaintyResponse)
def read_uncertainty(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    model: str | None = Query(default=None),
    split: str | None = Query(default=None),
    level: float | None = Query(default=None),
) -> store.UncertaintyResponse:
    return _with_static_cache(response, request, store.get_uncertainty(dataset or None, model or None, split or None, level))


@router.get("/v1/results/uncertainty/raw-by-bucket", response_model=store.RawByBucketResponse)
def read_raw_by_bucket(
    request: Request, response: Response, dataset: str | None = Query(default=None)
) -> store.RawByBucketResponse:
    return _with_static_cache(response, request, store.get_raw_by_bucket(dataset or None))


@router.get("/v1/results/intervals/{dataset}/{model}/{seed}/{unit}", response_model=store.UnitIntervalsResponse)
def read_unit_intervals(
    dataset: str,
    model: str,
    seed: int,
    unit: int,
    request: Request,
    response: Response,
    split: Literal["val", "test"] = Query(default="val"),
) -> store.UnitIntervalsResponse:
    return _with_static_cache(response, request, store.get_unit_intervals(dataset, model, seed, unit, split))


@router.get("/v1/results/attribution/global", response_model=store.GlobalAttributionResponse)
def read_attribution_global(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    model: str | None = Query(default=None),
    seed: int | None = Query(default=None),
) -> store.GlobalAttributionResponse:
    return _with_static_cache(response, request, store.get_attribution_global(dataset or None, model or None, seed))


@router.get("/v1/results/attribution/stability", response_model=store.StabilityResponse)
def read_attribution_stability(
    request: Request, response: Response, dataset: str | None = Query(default=None)
) -> store.StabilityResponse:
    return _with_static_cache(response, request, store.get_attribution_stability(dataset or None))


@router.get("/v1/results/attribution/components", response_model=store.ComponentAttributionResponse)
def read_attribution_components(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    model: str | None = Query(default=None),
) -> store.ComponentAttributionResponse:
    return _with_static_cache(response, request, store.get_attribution_components(dataset or None, model or None))


@router.get("/v1/results/attribution/local", response_model=store.LocalAttributionResponse)
def read_attribution_local(
    request: Request,
    response: Response,
    dataset: str | None = Query(default=None),
    model: str | None = Query(default=None),
) -> store.LocalAttributionResponse:
    return _with_static_cache(response, request, store.get_attribution_local(dataset or None, model or None))


@router.get("/v1/sensors", response_model=store.SensorsResponse)
def read_sensors(request: Request, response: Response) -> store.SensorsResponse:
    return _with_static_cache(response, request, store.get_sensors())


@router.get("/v1/kb/stats", response_model=store.KbStatsResponse)
def read_kb_stats(request: Request, response: Response) -> store.KbStatsResponse:
    return _with_static_cache(response, request, store.get_kb_stats())


@router.get("/v1/kb/documents", response_model=store.KbDocumentsResponse)
def read_kb_documents(request: Request, response: Response) -> store.KbDocumentsResponse:
    return _with_static_cache(response, request, store.get_kb_documents())


@router.get("/v1/results/retrieval/metrics", response_model=store.RetrievalMetricsResponse)
def read_retrieval_metrics(request: Request, response: Response) -> store.RetrievalMetricsResponse:
    return _with_static_cache(response, request, store.get_retrieval_metrics())


@router.get("/v1/results/retrieval/examples", response_model=store.RetrievalExamplesResponse)
def read_retrieval_examples(request: Request, response: Response) -> store.RetrievalExamplesResponse:
    return _with_static_cache(response, request, store.get_retrieval_examples())


@router.get("/v1/results/retrieval/gold", response_model=store.RetrievalGoldResponse)
def read_retrieval_gold(request: Request, response: Response) -> store.RetrievalGoldResponse:
    return _with_static_cache(response, request, store.get_retrieval_gold())


@router.get("/v1/results/explanations/summary", response_model=store.ExplanationsSummaryResponse)
def read_explanations_summary(request: Request, response: Response) -> store.ExplanationsSummaryResponse:
    return _with_static_cache(response, request, store.get_explanations_summary())


@router.get("/v1/results/axis3", response_model=store.Axis3Response)
def read_axis3(
    request: Request, response: Response, dataset: str | None = Query(default=None)
) -> store.Axis3Response:
    return _with_static_cache(response, request, store.get_axis3(dataset or None))


@router.get("/v1/results/relevance", response_model=store.RelevanceResponse)
def read_relevance(response: Response) -> store.RelevanceResponse:
    return _no_store(response, store.get_relevance())


@router.get("/v1/results/runs", response_model=store.RunsResponse)
def read_runs(request: Request, response: Response) -> store.RunsResponse:
    return _with_static_cache(response, request, store.get_runs())


@router.get("/v1/results/training-curves/{dataset}/{model}/{seed}", response_model=store.TrainingCurveResponse)
def read_training_curve(
    dataset: str, model: str, seed: int, request: Request, response: Response
) -> store.TrainingCurveResponse:
    return _with_static_cache(response, request, store.get_training_curve(dataset, model, seed))


@router.get("/v1/config", response_model=store.ConfigResponse)
def read_config(request: Request, response: Response) -> store.ConfigResponse:
    return _with_static_cache(response, request, store.get_config())


@router.get("/v1/verify", response_model=store.VerifyResponse)
def read_verify(response: Response) -> store.VerifyResponse:
    return _no_store(response, store.get_verify())


@router.get("/v1/figures", response_model=store.FiguresListResponse)
def read_figures(request: Request, response: Response) -> store.FiguresListResponse:
    return _with_static_cache(response, request, store.list_figures())


@router.get("/v1/figures/{figure_id}", response_class=FileResponse)
def read_figure_image(figure_id: str) -> FileResponse:
    p, _ = store.resolve_figure_file(figure_id)
    return FileResponse(p, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


# ---------------------------------------------------------------------------
# Write endpoints (Section 5.3)
# ---------------------------------------------------------------------------


@router.get("/v1/spot-check", response_model=store.SpotCheckListResponse)
def read_spot_check(response: Response) -> store.SpotCheckListResponse:
    return _no_store(response, store.get_spot_check())


@router.put("/v1/spot-check", response_model=store.SpotCheckUpdateResponse)
def write_spot_check(req: store.SpotCheckUpdateRequest, response: Response) -> store.SpotCheckUpdateResponse:
    return _no_store(response, store.update_spot_check(req))


@router.get("/v1/relevance-labels", response_model=store.RelevanceLabelsListResponse)
def read_relevance_labels(response: Response) -> store.RelevanceLabelsListResponse:
    return _no_store(response, store.get_relevance_labels())


@router.put("/v1/relevance-labels", response_model=store.RelevanceLabelUpdateResponse)
def write_relevance_label(
    req: store.RelevanceLabelUpdateRequest, response: Response
) -> store.RelevanceLabelUpdateResponse:
    return _no_store(response, store.update_relevance_label(req))


@router.post("/v1/relevance/rerun", response_model=store.RelevanceResponse)
def trigger_relevance_rerun(response: Response) -> store.RelevanceResponse:
    return _no_store(response, store.rerun_relevance_eval())
