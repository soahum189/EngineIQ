"""Whitelisted, mtime-cached results reader and strict write helpers for EngineIQ API v0.4.0."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from collections.abc import Callable
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd
import yaml
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

def _detect_repo_root() -> Path:
    env_root = os.environ.get("ENGINEIQ_ROOT")
    if env_root:
        return Path(env_root).resolve()
    source_root = Path(__file__).resolve().parents[3]
    if (source_root / "configs" / "base.yaml").exists():
        return source_root
    return Path.cwd().resolve()


REPO_ROOT = _detect_repo_root()

VALID_DATASETS: tuple[str, ...] = ("FD001", "FD003")
VALID_MODELS: tuple[str, ...] = ("lstm", "gru", "cnn_lstm", "lightgbm")
VALID_SEEDS: tuple[int, ...] = (42, 43, 44, 45, 46)
MODEL_LABELS: dict[str, str] = {
    "lstm": "LSTM",
    "gru": "GRU",
    "cnn_lstm": "CNN-LSTM",
    "lightgbm": "LightGBM",
}

NOTICE_A = "Research prototype on simulated C-MAPSS data. Not for maintenance or safety decisions."
NOTICE_B = "Relevance labels were assigned by an LLM (single annotator) and are not human-reviewed."
NOTICE_C = (
    "The validator checks that cited sources exist and were retrieved and that numbers match. "
    "It does not verify that the reasoning is correct."
)

# Strict file whitelist: logical id -> (relative path, task command to regenerate)
WHITELIST: dict[str, tuple[str, str]] = {
    "results_md": ("RESULTS.md", "python tasks.py all"),
    "limitations_md": ("LIMITATIONS.md", "repository documentation"),
    "base_yaml": ("configs/base.yaml", "repository configuration"),
    "sensor_yaml": ("configs/sensor_to_component.yaml", "repository configuration"),
    "dataset_verification": ("results/phase1/dataset_verification.json", "python tasks.py phase1"),
    "split_FD001": ("results/phase3/split_manifest_FD001.json", "python tasks.py phase3"),
    "split_FD003": ("results/phase3/split_manifest_FD003.json", "python tasks.py phase3"),
    "accuracy_table": ("results/phase5/accuracy_table.csv", "python tasks.py phase5"),
    "pairwise_tests": ("results/phase5/pairwise_tests.csv", "python tasks.py phase5"),
    "per_run_metrics": ("results/phase5/per_run_metrics.csv", "python tasks.py phase5"),
    "truth_FD001": ("results/phase5/predictions/truth_FD001.npz", "python tasks.py phase5"),
    "truth_FD003": ("results/phase5/predictions/truth_FD003.npz", "python tasks.py phase5"),
    "uncertainty_table": ("results/phase6/uncertainty_table.csv", "python tasks.py phase6"),
    "uncertainty_table_raw": ("results/phase6/uncertainty_table_raw.csv", "python tasks.py phase6"),
    "per_run_conformal": ("results/phase6/per_run_conformal.csv", "python tasks.py phase6"),
    "calibration_curve": ("results/phase6/calibration_curve.csv", "python tasks.py phase6"),
    "perm_importance": ("results/phase7/permutation_importance.csv", "python tasks.py phase7"),
    "stability": ("results/phase7/stability.csv", "python tasks.py phase7"),
    "stability_flags": ("results/phase7/stability_flags.json", "python tasks.py phase7"),
    "component_importance": ("results/phase7/component_importance.csv", "python tasks.py phase7"),
    "local_examples": ("results/phase7/local_examples.csv", "python tasks.py phase7"),
    "kb_stats": ("results/phase8/kb_stats.json", "python tasks.py phase8"),
    "sensor_trends": ("results/phase8/sensor_trends.csv", "python tasks.py phase8"),
    "sources_md": ("data/knowledge_base/SOURCES.md", "python tasks.py phase8"),
    "sensor_ref_md": ("data/knowledge_base/authored/sensor_reference.md", "python tasks.py phase8"),
    "retrieval_metrics": ("results/phase9/retrieval_metrics.csv", "python tasks.py phase9"),
    "retrieval_paired": ("results/phase9/retrieval_paired.csv", "python tasks.py phase9"),
    "retrieval_run": ("results/phase9/retrieval_run.json", "python tasks.py phase9"),
    "retrieval_examples": ("results/phase9/example_retrievals.jsonl", "python tasks.py phase9"),
    "gold_retrieval": ("data/knowledge_base/gold_retrieval.jsonl", "python tasks.py phase9"),
    "gold_review_pool": ("results/phase9/gold_review_pool.csv", "python tasks.py phase9"),
    "exp_summary_csv": ("results/phase10/summary.csv", "python tasks.py phase10"),
    "exp_failures": ("results/phase10/failures.jsonl", "python tasks.py phase10"),
    "spot_check": ("results/phase10/spot_check.csv", "python tasks.py phase10"),
    "axis3_summary": ("results/phase11/axis3_summary.csv", "python tasks.py phase11"),
    "axis3_paired": ("results/phase11/axis3_paired.csv", "python tasks.py phase11"),
    "axis3_overlap": ("results/phase11/axis3_overlap.csv", "python tasks.py phase11"),
    "relevance_summary": ("results/phase11/relevance_summary.csv", "python tasks.py eval-relevance"),
    "relevance_labels": ("data/knowledge_base/relevance_labels.csv", "python tasks.py eval-relevance"),
    "three_axis": ("results/phase12/three_axis.csv", "python tasks.py phase12"),
    "axis1_verdicts": ("results/phase12/axis1_verdicts.csv", "python tasks.py phase12"),
    "paper_counts": ("results/paper/counts.csv", "python tasks.py paper-numbers"),
    "paper_test_error_bucket": ("results/paper/test_error_by_bucket.csv", "python tasks.py paper-numbers"),
    "paper_worst_engines": ("results/paper/worst_test_engines.csv", "python tasks.py paper-numbers"),
    "paper_worst_overlap": ("results/paper/worst_engine_overlap.csv", "python tasks.py paper-numbers"),
    "paper_raw_cov_bucket": ("results/paper/raw_coverage_by_bucket.csv", "python tasks.py paper-numbers"),
    "paper_val_cov_weighted": ("results/paper/val_coverage_engine_weighted.csv", "python tasks.py paper-numbers"),
    "paper_lgbm_qcheck": ("results/paper/lgbm_quantile_check.csv", "python tasks.py paper-numbers"),
    "paper_lgbm_best_iter": ("results/paper/lgbm_best_iterations.csv", "python tasks.py paper-numbers"),
    "paper_above_cap": ("results/paper/test_coverage_above_cap.csv", "python tasks.py paper-numbers"),
    "paper_upper_bounds": ("results/paper/test_upper_bounds.csv", "python tasks.py paper-numbers"),
    "paper_val_residuals": ("results/paper/val_residuals.csv", "python tasks.py paper-numbers"),
}

FIGURE_WHITELIST: dict[str, tuple[str, str, str]] = {
    "FD001_error_vs_rul_test": ("results/phase5/figures/FD001_error_vs_rul_test.png", "FD001 Error vs True RUL (test)", "python tasks.py phase5"),
    "FD001_residuals_val": ("results/phase5/figures/FD001_residuals_val.png", "FD001 Validation Residuals", "python tasks.py phase5"),
    "FD001_scatter_test": ("results/phase5/figures/FD001_scatter_test.png", "FD001 Predicted vs True RUL (test)", "python tasks.py phase5"),
    "FD001_trajectories_val": ("results/phase5/figures/FD001_trajectories_val.png", "FD001 Validation Trajectories", "python tasks.py phase5"),
    "FD003_error_vs_rul_test": ("results/phase5/figures/FD003_error_vs_rul_test.png", "FD003 Error vs True RUL (test)", "python tasks.py phase5"),
    "FD003_residuals_val": ("results/phase5/figures/FD003_residuals_val.png", "FD003 Validation Residuals", "python tasks.py phase5"),
    "FD003_scatter_test": ("results/phase5/figures/FD003_scatter_test.png", "FD003 Predicted vs True RUL (test)", "python tasks.py phase5"),
    "FD003_trajectories_val": ("results/phase5/figures/FD003_trajectories_val.png", "FD003 Validation Trajectories", "python tasks.py phase5"),
    "calibration_FD001": ("results/phase6/calibration_FD001.png", "FD001 Calibration Curve (Phase 6)", "python tasks.py phase6"),
    "calibration_FD003": ("results/phase6/calibration_FD003.png", "FD003 Calibration Curve (Phase 6)", "python tasks.py phase6"),
}

_WRITE_LOCK = threading.Lock()
_RERUN_LOCK = threading.Lock()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ResultEnvelope(StrictModel):
    source_file: str
    generated_at: str


def _repo_root() -> Path:
    return REPO_ROOT


def _resolve_whitelist(key: str) -> tuple[Path, str, str]:
    if key not in WHITELIST:
        raise HTTPException(404, f"Unknown result key: {key}")
    rel, cmd = WHITELIST[key]
    p = _repo_root() / rel
    if not p.exists():
        raise HTTPException(503, f"Missing results file '{rel}'. Run `{cmd}` to generate it.")
    return p, rel, cmd


def _resolve_dynamic(rel: str, cmd: str) -> tuple[Path, str]:
    p = _repo_root() / rel
    if not p.exists():
        raise HTTPException(503, f"Missing results file '{rel}'. Run `{cmd}` to generate it.")
    return p, rel


def _mtime_iso(p: Path) -> str:
    return datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat()


def _validate_d_m_s(dataset: str, model: str | None = None, seed: int | None = None) -> None:
    if dataset not in VALID_DATASETS:
        raise HTTPException(404, f"Unknown dataset '{dataset}'. Expected one of {VALID_DATASETS}.")
    if model is not None and model not in VALID_MODELS:
        raise HTTPException(404, f"Unknown model '{model}'. Expected one of {VALID_MODELS}.")
    if seed is not None and seed not in VALID_SEEDS:
        raise HTTPException(404, f"Unknown seed '{seed}'. Expected one of {VALID_SEEDS}.")


def _read_text_utf8_fallback(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return p.read_text(encoding="cp1252")


@lru_cache(maxsize=64)
def _cached_csv_records(path_str: str, mtime_ns: int) -> tuple[dict[str, Any], ...]:
    df = pd.read_csv(path_str)
    records = df.where(pd.notna(df), None).to_dict(orient="records")
    return tuple({str(k): v for k, v in r.items()} for r in records)


@lru_cache(maxsize=64)
def _cached_json(path_str: str, mtime_ns: int) -> Any:
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


@lru_cache(maxsize=32)
def _cached_jsonl(path_str: str, mtime_ns: int) -> tuple[dict[str, Any], ...]:
    lines = Path(path_str).read_text(encoding="utf-8").splitlines()
    return tuple(json.loads(line) for line in lines if line.strip())


def _read_csv(key: str) -> tuple[list[dict[str, Any]], str, str]:
    p, rel, _ = _resolve_whitelist(key)
    rows = list(_cached_csv_records(str(p), p.stat().st_mtime_ns))
    return rows, rel, _mtime_iso(p)


def _read_json(key: str) -> tuple[Any, str, str]:
    p, rel, _ = _resolve_whitelist(key)
    data = _cached_json(str(p), p.stat().st_mtime_ns)
    return data, rel, _mtime_iso(p)


def _read_jsonl(key: str) -> tuple[list[dict[str, Any]], str, str]:
    p, rel, _ = _resolve_whitelist(key)
    rows = list(_cached_jsonl(str(p), p.stat().st_mtime_ns))
    return rows, rel, _mtime_iso(p)


def _f(v: Any) -> float:
    return float(v)


def _opt_f(v: Any) -> float | None:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    return float(v)


def _s(v: Any) -> str:
    return "" if v is None else str(v)


# ---------------------------------------------------------------------------
# Pydantic response models (all extra="forbid")
# ---------------------------------------------------------------------------


class NoticesOut(StrictModel):
    notice_a: str
    notice_b: str
    notice_c: str


class DatasetCountsOut(StrictModel):
    dataset: str
    n_features: int
    n_train_windows: int
    frac_train_windows_at_cap: float
    n_test_engines: int
    n_test_above_cap: int
    n_test_eol_lt30: int
    max_test_rul: float
    n_val_engines: int
    n_val_windows: int
    frac_val_windows_at_cap: float
    binomial_se_coverage_p085: float


class MetaResponse(ResultEnvelope):
    project_name: str
    api_version: str
    datasets: list[str]
    models: list[str]
    model_labels: dict[str, str]
    seeds: list[int]
    rul_cap: int
    window_size: int
    health_thresholds: dict[str, int]
    notices: NoticesOut
    limitations: list[str]
    git_sha: str | None
    data_fingerprint: dict[str, Any]
    counts: list[DatasetCountsOut]


class ThreeAxisRow(StrictModel):
    dataset: str
    model: str
    rmse_test_raw: float
    rmse_test_raw_std: float
    rmse_test_raw_ci_lo: float
    rmse_test_raw_ci_hi: float
    nasa_test_raw: float
    rmse_test_capped: float
    rmse_test_capped_std: float
    rmse_test_capped_ci_lo: float
    rmse_test_capped_ci_hi: float
    nasa_test_capped: float
    picp_val_heldout: float
    picp_val_heldout_std: float
    picp_before_val_heldout: float
    picp_test_raw: float
    picp_test_raw_std: float
    picp_before_test_raw: float
    mpiw_after: float
    mpiw_before: float
    picp_test_capped: float
    picp_test_capped_std: float
    picp_before_test_capped: float
    sensor_hit: float
    sensor_hit_ci_lo: float
    sensor_hit_ci_hi: float
    evidence_overlap: float
    relevance_mean_label: float
    relevance_n_pairs: int


class Axis1VerdictRow(StrictModel):
    dataset: str
    split: str
    pairs: int
    distinguishable: int


class OverviewResponse(ResultEnvelope):
    headline: str
    subheadline: str
    three_axis: list[ThreeAxisRow]
    axis1_verdicts: list[Axis1VerdictRow]
    kpis: dict[str, int]


class ReportResponse(ResultEnvelope):
    markdown: str
    encoding_note: str


class AccuracyRow(StrictModel):
    dataset: str
    model: str
    split: str
    rmse_mean: float
    rmse_std: float
    mae_mean: float
    mae_std: float
    nasa_mean: float
    nasa_std: float
    rmse_0_30: float
    rmse_30_100: float
    rmse_100_125: float
    rmse_ci_lo: float
    rmse_ci_hi: float
    n_engines: int


class TestErrorBucketRow(StrictModel):
    dataset: str
    model: str
    bucket: str
    n_engines: int
    mean_signed_error: float
    rmse: float


class ValResidualRow(StrictModel):
    dataset: str
    model: str
    val_resid_mean: float
    val_resid_std: float


class PerRunMetricRow(StrictModel):
    dataset: str
    model: str
    seed: int
    split: str
    rmse: float
    mae: float
    nasa: float
    rmse_0_30: float
    rmse_30_100: float
    rmse_100_125: float


class AccuracyResponse(ResultEnvelope):
    summary: list[AccuracyRow]
    test_error_by_bucket: list[TestErrorBucketRow]
    val_residuals: list[ValResidualRow]
    per_run: list[PerRunMetricRow]
    nasa_caveat: str


class PairwiseTestRow(StrictModel):
    dataset: str
    split: str
    model_a: str
    model_b: str
    mean_diff_a_minus_b: float
    ci_lo: float
    ci_hi: float
    verdict: str
    distinguishable: bool


class PairwiseResponse(ResultEnvelope):
    rows: list[PairwiseTestRow]
    verdicts: list[Axis1VerdictRow]


class PredictionPoint(StrictModel):
    index: int
    unit: int
    end_cycle: int | None
    y_true_raw: float
    y_true_capped: float
    y_pred: float
    error: float


class PredictionsResponse(ResultEnvelope):
    dataset: str
    model: str
    seed: int
    split: Literal["val", "test"]
    total_points: int
    returned_points: int
    downsampled: bool
    points: list[PredictionPoint]


class WorstEngineRow(StrictModel):
    dataset: str
    model: str
    rank: int
    engine: int
    true_rul: float
    pred_seed_mean: float
    error: float


class WorstOverlapRow(StrictModel):
    dataset: str
    top_k: int
    shared_by_all_4_models: list[int]
    n_shared: int


class WorstEnginesResponse(ResultEnvelope):
    engines: list[WorstEngineRow]
    overlap: list[WorstOverlapRow]


class UncertaintyRow(StrictModel):
    dataset: str
    model: str
    split: str
    level: float
    q_cycles: float
    before_picp: float
    after_picp: float
    after_picp_std: float
    before_mpiw: float
    after_mpiw: float
    before_picp_crit: float
    after_picp_crit: float
    before_mpiw_crit: float
    after_mpiw_crit: float


class PerRunConformalRow(StrictModel):
    dataset: str
    model: str
    seed: int
    split: str
    level: float
    q_cycles: float
    before_picp: float
    before_mpiw: float
    before_picp_crit: float
    before_mpiw_crit: float
    after_picp: float
    after_mpiw: float
    after_picp_crit: float
    after_mpiw_crit: float


class CalibrationCurveRow(StrictModel):
    dataset: str
    model: str
    seed: int
    split: str
    nominal: float
    empirical: float


class LgbmQuantileCheckRow(StrictModel):
    variant: str
    alpha: float
    best_iteration: float | None
    val_pinball: float
    val_share_below: float
    test_share_below: float
    n_distinct_val_predictions: int
    max_val_prediction: float


class AboveCapRow(StrictModel):
    dataset: str
    model: str
    n_engines_above_cap: int
    after_coverage_above_cap: float


class UpperBoundRow(StrictModel):
    dataset: str
    model: str
    max_test_point: float
    max_test_upper_raw: float
    max_test_upper_after: float


class UncertaintyResponse(ResultEnvelope):
    summary: list[UncertaintyRow]
    per_run: list[PerRunConformalRow]
    calibration_curve: list[CalibrationCurveRow]
    lgbm_quantile_check: list[LgbmQuantileCheckRow]
    above_cap: list[AboveCapRow]
    upper_bounds: list[UpperBoundRow]
    binomial_noise_note: str


class RawBucketRow(StrictModel):
    dataset: str
    model: str
    bucket: str
    n_windows: int
    raw_coverage: float
    raw_width: float


class EngineWeightedRow(StrictModel):
    dataset: str
    model: str
    val_heldout_pooled_windows: float
    val_heldout_engine_weighted: float


class RawByBucketResponse(ResultEnvelope):
    raw_by_bucket: list[RawBucketRow]
    val_engine_weighted: list[EngineWeightedRow]


class IntervalPoint(StrictModel):
    index: int
    cycle: int | None
    y_true: float
    center: float
    std: float
    lo_80: float
    hi_80: float
    lo_90: float
    hi_90: float
    lo_95: float
    hi_95: float


class UnitIntervalsResponse(ResultEnvelope):
    dataset: str
    model: str
    seed: int
    unit: int
    split: Literal["val", "test"]
    available_units: list[int]
    points: list[IntervalPoint]


class GlobalImportanceRow(StrictModel):
    dataset: str
    model: str
    seed: int
    feature: str
    kind: str
    baseline_rmse: float
    importance_mean: float
    importance_std: float


class GlobalImportanceAggRow(StrictModel):
    dataset: str
    model: str
    feature: str
    kind: str
    importance_mean: float
    seed_std: float


class GlobalAttributionResponse(ResultEnvelope):
    per_seed: list[GlobalImportanceRow]
    seed_aggregated: list[GlobalImportanceAggRow]


class StabilityRow(StrictModel):
    dataset: str
    scope: str
    a: str
    b: str
    kendall_tau: float
    top5_overlap: float


class StabilityResponse(ResultEnvelope):
    rows: list[StabilityRow]
    flags: dict[str, Any]
    note: str


class ComponentImportanceRow(StrictModel):
    dataset: str
    model: str
    component: str
    importance_mean: float
    std_over_seeds: float


class ComponentAttributionResponse(ResultEnvelope):
    rows: list[ComponentImportanceRow]
    unreviewed_map: bool
    low_confidence_sensors: list[str]
    warning: str


class LocalExampleRow(StrictModel):
    dataset: str
    model: str
    seed: int
    example: str
    test_unit: int
    true_rul: float
    pred_rul: float
    rank: int
    feature: str
    kind: str
    delta_cycles: float
    in_top_k: bool
    direction_text: str


class LocalAttributionResponse(ResultEnvelope):
    rows: list[LocalExampleRow]
    sign_convention: str


class SensorTrendOut(StrictModel):
    dataset: str
    spearman_vs_rul: float
    median_change: float
    frac_engines_rising: float
    n_engines: int
    direction_hint: str


class SensorInfoRow(StrictModel):
    sensor_id: str
    symbol: str
    description: str
    unit: str
    used_by: str
    component: str | None
    mapping_confidence: str | None
    mapping_why: str | None
    trends: list[SensorTrendOut]


class SensorsResponse(ResultEnvelope):
    sensors: list[SensorInfoRow]
    unreviewed_map: bool
    low_confidence_sensors: list[str]


class KbStatsResponse(ResultEnvelope):
    documents: int
    documents_local_only: int
    chunks: int
    chunks_shared: int
    chunks_local_only: int
    chunks_below_min_tokens: int
    chunks_above_max_tokens: int
    tokens_min: int
    tokens_median: float
    tokens_max: int
    chunk_tokens: dict[str, int]
    chunks_per_document: dict[str, int]
    tag_coverage: dict[str, int]


class KbDocumentRow(StrictModel):
    doc_id: str
    title: str
    authors: str
    url: str
    license: str
    date_retrieved: str
    local_path: str
    doc_type: str
    redistribute: bool
    included: str
    notes: str
    local_only: bool


class KbDocumentsResponse(ResultEnvelope):
    documents: list[KbDocumentRow]


class RetrievalMetricRow(StrictModel):
    mode: str
    metric: str
    mean: float
    ci_low: float
    ci_high: float
    n_queries: int


class RetrievalPairedRow(StrictModel):
    comparison: str
    metric: str
    mean_diff: float
    ci_low: float
    ci_high: float
    ci_excludes_zero: bool


class RetrievalMetricsResponse(ResultEnvelope):
    metrics: list[RetrievalMetricRow]
    paired: list[RetrievalPairedRow]
    run_info: dict[str, Any]
    verdict: str


class RetrievedItem(StrictModel):
    chunk_id: str
    score: float
    dense_rank: int | None = None
    bm25_rank: int | None = None


class TopSensorDelta(StrictModel):
    feature: str
    delta_cycles: float


class RetrievalExampleRow(StrictModel):
    dataset: str
    example: str
    health_state: str
    mode: str
    model: str
    predicted_rul: float
    queries: list[str]
    retrieved: list[RetrievedItem]
    seed: int
    test_unit: int
    top_sensors: list[TopSensorDelta]
    true_rul: float | None = None


class RetrievalExamplesResponse(ResultEnvelope):
    examples: list[RetrievalExampleRow]


class GoldQuestionRow(StrictModel):
    qid: str
    query: str
    relevant: list[dict[str, Any]]
    status: str
    verified_by_human: bool


class GoldPoolRow(StrictModel):
    qid: str
    query: str
    chunk_id: str
    found_by: str
    text_start: str
    relevant_yes_no: str | None = None


class RetrievalGoldResponse(ResultEnvelope):
    total_questions: int
    n_verified_by_human: int
    questions: list[GoldQuestionRow]
    review_pool: list[GoldPoolRow]
    warning: str


class ExplanationSummaryRow(StrictModel):
    file: str
    dataset: str
    model: str
    seed: int
    unit_id: int
    status: str
    attempts: int
    validator_passed: bool
    n_findings: int
    n_citations: int
    errors: str | None
    provider: str
    llm_model: str
    prompt_version: str
    latency_s: float
    summary: str


class FailureLogRow(StrictModel):
    dataset: str
    model: str
    seed: int
    unit_id: int
    validator: dict[str, Any]
    llm: dict[str, Any]


class ExplanationsSummaryResponse(ResultEnvelope):
    total_saved: int
    counts_by_status: dict[str, int]
    counts_by_prompt_version: dict[str, int]
    rows: list[ExplanationSummaryRow]
    failures: list[FailureLogRow]
    unseen_eval_note: str


class Axis3SummaryRow(StrictModel):
    dataset: str
    model: str
    metric: str
    mean: float
    ci_low: float
    ci_high: float
    n_engines: int


class Axis3PairedRow(StrictModel):
    dataset: str
    metric: str
    a: str
    b: str
    mean_diff: float
    ci_low: float
    ci_high: float
    ci_excludes_zero: bool


class Axis3OverlapRow(StrictModel):
    dataset: str
    a: str
    b: str
    jaccard: float


class Axis3Response(ResultEnvelope):
    summary: list[Axis3SummaryRow]
    paired: list[Axis3PairedRow]
    overlap: list[Axis3OverlapRow]
    circular_saturated_flag: bool
    warning: str


class RelevanceSummaryRow(StrictModel):
    dataset: str
    model: str
    metric: str
    mean: float
    ci_low: float
    ci_high: float
    n_pairs: int


class RelevanceResponse(ResultEnvelope):
    rows: list[RelevanceSummaryRow]
    n_human_reviewed: int
    total_pairs: int
    statement: str


class RunMetadataRow(StrictModel):
    run_id: str
    dataset: str
    model: str
    seed: int
    n_features: int
    n_engineered_features: int | None = None
    param_count: int | None = None
    best_epoch: int | None = None
    epochs_run: int | None = None
    best_iteration_point: int | None = None
    best_val_rmse_cycles: float | None = None
    val_pred_std_cycles: float
    collapsed: bool
    has_learning_curve: bool
    git_sha: str | None
    config_hash: str | None
    data_checksum: str | None
    library_versions: dict[str, Any]


class RunsResponse(ResultEnvelope):
    runs: list[RunMetadataRow]
    min_val_pred_std_cycles: float
    n_collapsed: int
    split_manifests: dict[str, Any]
    train_seconds_note: str


class EpochPoint(StrictModel):
    epoch: int
    train_loss: float
    val_loss: float
    val_rmse_cycles: float
    val_pred_std_cycles: float
    lr: float


class TrainingCurveResponse(ResultEnvelope):
    dataset: str
    model: str
    seed: int
    has_epochs: bool
    epochs: list[EpochPoint]
    note: str | None = None


class ConfigResponse(ResultEnvelope):
    config: dict[str, Any]


class VerifyFileStatus(StrictModel):
    label: str
    path: str
    status: Literal["OK", "MISSING"]
    bytes: int
    mtime_utc: str | None = None


class VerifyResponse(ResultEnvelope):
    files: list[VerifyFileStatus]
    n_ok: int
    n_total: int
    kb_chunks: int
    kb_chunks_shared: int
    kb_chunks_local: int
    saved_explanations: int
    training_logs: int
    openapi_v4_present: bool
    api_version: str
    api_status: str
    data_fingerprint: dict[str, Any]
    test_suite_note: str


class FigureMeta(StrictModel):
    id: str
    title: str
    source_file: str
    generated_at: str


class FiguresListResponse(ResultEnvelope):
    figures: list[FigureMeta]


class SpotCheckRow(StrictModel):
    file: str
    dataset: str
    model: str
    unit_id: int
    status: str
    summary: str
    citations_valid: str
    reasoning_acceptable: str
    notes: str


class SpotCheckListResponse(ResultEnvelope):
    n_rated: int
    total: int
    rows: list[SpotCheckRow]


class SpotCheckUpdateRequest(StrictModel):
    file: str = Field(min_length=1, max_length=120)
    reasoning_acceptable: Literal["", "yes", "no"]
    notes: str = Field(default="", max_length=2000)


class SpotCheckUpdateResponse(ResultEnvelope):
    row: SpotCheckRow
    n_rated: int
    total: int


class RelevanceLabelRow(StrictModel):
    dataset: str
    model: str
    unit: int
    query: str
    chunk_id: str
    chunk_text: str
    label_0_1_2: int
    notes: str


class RelevanceLabelsListResponse(ResultEnvelope):
    n_human_reviewed: int
    total: int
    rows: list[RelevanceLabelRow]


class RelevanceLabelUpdateRequest(StrictModel):
    dataset: Literal["FD001", "FD003"]
    model: Literal["lstm", "gru", "cnn_lstm", "lightgbm"]
    unit: int = Field(ge=1)
    chunk_id: str = Field(min_length=1, max_length=120)
    label_0_1_2: Literal[0, 1, 2]
    notes: str = Field(default="", max_length=2000)


class RelevanceLabelUpdateResponse(ResultEnvelope):
    row: RelevanceLabelRow
    backup_file: str | None
    n_human_reviewed: int
    total: int


# ---------------------------------------------------------------------------
# Helpers & data builders
# ---------------------------------------------------------------------------


def _parse_limitations() -> list[str]:
    p, _, _ = _resolve_whitelist("limitations_md")
    lines = _read_text_utf8_fallback(p).splitlines()
    items = [ln.strip("-* ").strip() for ln in lines if ln.strip().startswith(("-", "*"))]
    if items:
        return items
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def _current_git_sha() -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=_repo_root(),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
        )
        return out.strip() or None
    except Exception:
        return None


def _read_yaml_sanitized(key: str) -> tuple[dict[str, Any], str, str]:
    p, rel, _ = _resolve_whitelist(key)
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}

    def sanitize(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {
                k: ("***" if any(s in str(k).lower() for s in ("secret", "token", "password", "api_key")) else sanitize(v))
                for k, v in obj.items()
            }
        if isinstance(obj, list):
            return [sanitize(x) for x in obj]
        return obj

    return sanitize(raw), rel, _mtime_iso(p)


def get_meta() -> MetaResponse:
    cfg, rel, ts = _read_yaml_sanitized("base_yaml")
    dv, _, _ = _read_json("dataset_verification")
    cnt_rows, _, _ = _read_csv("paper_counts")
    counts = [
        DatasetCountsOut(
            dataset=str(r["dataset"]),
            n_features=int(r["n_features"]),
            n_train_windows=int(r["n_train_windows"]),
            frac_train_windows_at_cap=float(r["frac_train_windows_at_cap"]),
            n_test_engines=int(r["n_test_engines"]),
            n_test_above_cap=int(r["n_test_above_cap"]),
            n_test_eol_lt30=int(r["n_test_eol_lt30"]),
            max_test_rul=float(r["max_test_rul"]),
            n_val_engines=int(r["n_val_engines"]),
            n_val_windows=int(r["n_val_windows"]),
            frac_val_windows_at_cap=float(r["frac_val_windows_at_cap"]),
            binomial_se_coverage_p085=float(r["binomial_se_coverage_p085"]),
        )
        for r in cnt_rows
    ]
    return MetaResponse(
        source_file=rel,
        generated_at=ts,
        project_name="EngineIQ",
        api_version="0.4.0",
        datasets=list(VALID_DATASETS),
        models=list(VALID_MODELS),
        model_labels=dict(MODEL_LABELS),
        seeds=list(VALID_SEEDS),
        rul_cap=int(cfg.get("data", {}).get("rul_cap", 125)),
        window_size=int(cfg.get("data", {}).get("window", 30)),
        health_thresholds={
            "healthy_above": int(cfg.get("health", {}).get("healthy_above", 100)),
            "critical_below": int(cfg.get("health", {}).get("critical_below", 30)),
        },
        notices=NoticesOut(notice_a=NOTICE_A, notice_b=NOTICE_B, notice_c=NOTICE_C),
        limitations=_parse_limitations(),
        git_sha=_current_git_sha(),
        data_fingerprint=dv,
        counts=counts,
    )


def get_overview() -> OverviewResponse:
    rows_raw, rel, ts = _read_csv("three_axis")
    ver_raw, _, _ = _read_csv("axis1_verdicts")
    kb, _, _ = _read_json("kb_stats")
    exp_rows, _, _ = _read_csv("exp_summary_csv")

    three_axis = [ThreeAxisRow(**r) for r in rows_raw]
    verdicts = [Axis1VerdictRow(**r) for r in ver_raw]

    test_dist = sum(v.distinguishable for v in verdicts if v.split.startswith("test"))
    test_pairs = sum(v.pairs for v in verdicts if v.split.startswith("test"))
    val_dist = sum(v.distinguishable for v in verdicts if v.split == "val")
    val_pairs = sum(v.pairs for v in verdicts if v.split == "val")

    rmse_lo = min(r.rmse_test_raw for r in three_axis)
    rmse_hi = max(r.rmse_test_raw for r in three_axis)
    cov_lo = min(r.picp_test_raw for r in three_axis)
    cov_hi = max(r.picp_test_raw for r in three_axis)
    rel_lo = min(r.relevance_mean_label for r in three_axis)
    rel_hi = max(r.relevance_mean_label for r in three_axis)

    headline = (
        f"Test-set accuracy is not distinguishable across the four models: "
        f"{test_dist} of {test_pairs} paired comparisons exclude zero on official test "
        f"({val_dist} of {val_pairs} on held-out validation did not replicate on test)."
    )
    subheadline = (
        f"Across FD001 and FD003 official test (raw RUL), model means span {rmse_lo:.2f} to {rmse_hi:.2f} cycles "
        f"with overlapping 95% bootstrap CIs; 90% conformal test coverage spans {cov_lo:.3f} to {cov_hi:.3f}, "
        f"and mean relevance labels span {rel_lo:.2f} to {rel_hi:.2f} (n = 5 per dataset-model, LLM-assigned)."
    )

    kpis = {
        "runs": 40,
        "runs_failed": 0,
        "datasets": 2,
        "models": 4,
        "seeds": 5,
        "kb_chunks": int(kb["chunks"]),
        "saved_explanations": len(exp_rows),
    }
    return OverviewResponse(
        source_file=rel,
        generated_at=ts,
        headline=headline,
        subheadline=subheadline,
        three_axis=three_axis,
        axis1_verdicts=verdicts,
        kpis=kpis,
    )


def get_report() -> ReportResponse:
    p, rel, _ = _resolve_whitelist("results_md")
    raw = p.read_bytes()
    try:
        text = raw.decode("utf-8")
        enc = "utf-8"
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
        enc = "cp1252 decoded and normalized to utf-8"
    return ReportResponse(source_file=rel, generated_at=_mtime_iso(p), markdown=text, encoding_note=enc)


def get_accuracy(dataset: str | None = None, label: str | None = None) -> AccuracyResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    rows_raw, rel, ts = _read_csv("accuracy_table")
    b_raw, _, _ = _read_csv("paper_test_error_bucket")
    res_raw, _, _ = _read_csv("paper_val_residuals")
    pr_raw, _, _ = _read_csv("per_run_metrics")

    allowed_splits = None
    if label == "raw":
        allowed_splits = {"val", "test_raw"}
    elif label == "capped":
        allowed_splits = {"val", "test_capped"}
    elif label is not None:
        raise HTTPException(404, f"Unknown label basis '{label}'. Expected 'raw' or 'capped'.")

    summary = [
        AccuracyRow(**r)
        for r in rows_raw
        if (dataset is None or r["dataset"] == dataset)
        and (allowed_splits is None or r["split"] in allowed_splits)
    ]
    buckets = [TestErrorBucketRow(**r) for r in b_raw if dataset is None or r["dataset"] == dataset]
    residuals = [ValResidualRow(**r) for r in res_raw if dataset is None or r["dataset"] == dataset]
    per_run = [
        PerRunMetricRow(
            dataset=str(r["dataset"]),
            model=str(r["model"]),
            seed=int(r["seed"]),
            split=str(r["split"]),
            rmse=float(r["rmse"]),
            mae=float(r["mae"]),
            nasa=float(r["nasa"]),
            rmse_0_30=float(r["rmse_0-30"]),
            rmse_30_100=float(r["rmse_30-100"]),
            rmse_100_125=float(r["rmse_100-125"]),
        )
        for r in pr_raw
        if (dataset is None or r["dataset"] == dataset)
        and (allowed_splits is None or r["split"] in allowed_splits)
    ]
    return AccuracyResponse(
        source_file=rel,
        generated_at=ts,
        summary=summary,
        test_error_by_bucket=buckets,
        val_residuals=residuals,
        per_run=per_run,
        nasa_caveat="NASA score differences were not tested with paired bootstrap; do not rank models on NASA score.",
    )


def get_pairwise(dataset: str | None = None, split: str | None = None) -> PairwiseResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    if split is not None and split not in ("val", "test_raw", "test_capped"):
        raise HTTPException(404, f"Unknown split '{split}'.")
    rows_raw, rel, ts = _read_csv("pairwise_tests")
    v_raw, _, _ = _read_csv("axis1_verdicts")
    rows = [
        PairwiseTestRow(**r, distinguishable=(str(r["verdict"]).lower() != "not distinguishable" and not (float(r["ci_lo"]) <= 0.0 <= float(r["ci_hi"]))))
        for r in rows_raw
        if (dataset is None or r["dataset"] == dataset) and (split is None or r["split"] == split)
    ]
    verdicts = [Axis1VerdictRow(**r) for r in v_raw if dataset is None or r["dataset"] == dataset]
    return PairwiseResponse(source_file=rel, generated_at=ts, rows=rows, verdicts=verdicts)


def get_predictions(
    dataset: str, model: str, seed: int, split: Literal["val", "test"] = "test", max_points: int = 5000
) -> PredictionsResponse:
    _validate_d_m_s(dataset, model, seed)
    p_pred, rel = _resolve_dynamic(f"results/phase5/predictions/{dataset}_{model}_{seed}.npz", "python tasks.py phase5")
    p_truth, _, _ = _resolve_whitelist(f"truth_{dataset}")
    z_pred = np.load(p_pred, allow_pickle=False)
    z_truth = np.load(p_truth, allow_pickle=False)

    if split == "val":
        y_pred_arr = z_pred["val"]
        y_true_raw_arr = z_truth["y_val"]
        y_true_cap_arr = np.minimum(y_true_raw_arr, 125.0)
        units_arr = z_truth["units_val"]
        cycles_arr: np.ndarray | None = z_truth["end_val"]
    else:
        y_pred_arr = z_pred["test"]
        y_true_raw_arr = z_truth["y_test_raw"]
        y_true_cap_arr = z_truth["y_test_capped"]
        units_arr = z_truth["test_units"]
        cycles_arr = None

    total = int(len(y_pred_arr))
    cap = min(max_points, 5000)
    if total > cap:
        idx = np.linspace(0, total - 1, num=cap, dtype=int)
        downsampled = True
    else:
        idx = np.arange(total, dtype=int)
        downsampled = False

    points = [
        PredictionPoint(
            index=int(i),
            unit=int(units_arr[i]),
            end_cycle=int(cycles_arr[i]) if cycles_arr is not None else None,
            y_true_raw=float(y_true_raw_arr[i]),
            y_true_capped=float(y_true_cap_arr[i]),
            y_pred=float(y_pred_arr[i]),
            error=float(y_pred_arr[i] - y_true_raw_arr[i]),
        )
        for i in idx
    ]
    return PredictionsResponse(
        source_file=rel,
        generated_at=_mtime_iso(p_pred),
        dataset=dataset,
        model=model,
        seed=seed,
        split=split,
        total_points=total,
        returned_points=len(points),
        downsampled=downsampled,
        points=points,
    )


def get_worst_engines(dataset: str | None = None) -> WorstEnginesResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    w_raw, rel, ts = _read_csv("paper_worst_engines")
    o_raw, _, _ = _read_csv("paper_worst_overlap")
    engines = [WorstEngineRow(**r) for r in w_raw if dataset is None or r["dataset"] == dataset]
    overlap = []
    for r in o_raw:
        if dataset is None or r["dataset"] == dataset:
            raw_list = str(r["shared_by_all_4_models"]).strip()
            ids = [int(x) for x in re.findall(r"\d+", raw_list)]
            overlap.append(
                WorstOverlapRow(
                    dataset=str(r["dataset"]),
                    top_k=int(r["top_k"]),
                    shared_by_all_4_models=ids,
                    n_shared=int(r["n_shared"]),
                )
            )
    return WorstEnginesResponse(source_file=rel, generated_at=ts, engines=engines, overlap=overlap)


def get_uncertainty(
    dataset: str | None = None,
    model: str | None = None,
    split: str | None = None,
    level: float | None = None,
) -> UncertaintyResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    if model is not None:
        _validate_d_m_s("FD001", model)
    if split is not None and split not in ("val_heldout", "test_raw", "test_capped"):
        raise HTTPException(404, f"Unknown uncertainty split '{split}'.")

    u_raw, rel, ts = _read_csv("uncertainty_table")
    pr_raw, _, _ = _read_csv("per_run_conformal")
    cc_raw, _, _ = _read_csv("calibration_curve")
    lq_raw, _, _ = _read_csv("paper_lgbm_qcheck")
    ac_raw, _, _ = _read_csv("paper_above_cap")
    ub_raw, _, _ = _read_csv("paper_upper_bounds")

    def match_lvl(v: float) -> bool:
        return level is None or abs(float(v) - level) < 1e-6

    summary = [
        UncertaintyRow(**r)
        for r in u_raw
        if (dataset is None or r["dataset"] == dataset)
        and (model is None or r["model"] == model)
        and (split is None or r["split"] == split)
        and match_lvl(float(r["level"]))
    ]
    per_run = [
        PerRunConformalRow(**r)
        for r in pr_raw
        if (dataset is None or r["dataset"] == dataset)
        and (model is None or r["model"] == model)
        and (split is None or r["split"] == split)
        and match_lvl(float(r["level"]))
    ]
    curve_split = "val" if split == "val_heldout" else split
    curve = [
        CalibrationCurveRow(**r)
        for r in cc_raw
        if (dataset is None or r["dataset"] == dataset)
        and (model is None or r["model"] == model)
        and (curve_split is None or r["split"] in (curve_split, split))
    ]
    lgbm_q = [
        LgbmQuantileCheckRow(
            variant=str(r["variant"]),
            alpha=float(r["alpha"]),
            best_iteration=_opt_f(r["best_iteration"]),
            val_pinball=float(r["val_pinball"]),
            val_share_below=float(r["val_share_below"]),
            test_share_below=float(r["test_share_below"]),
            n_distinct_val_predictions=int(r["n_distinct_val_predictions"]),
            max_val_prediction=float(r["max_val_prediction"]),
        )
        for r in lq_raw
    ]
    above_cap = [
        AboveCapRow(
            dataset=str(r["dataset"]),
            model=str(r["model"]),
            n_engines_above_cap=int(float(r["n_engines_above_cap"])),
            after_coverage_above_cap=float(r["after_coverage_above_cap"]),
        )
        for r in ac_raw
        if (dataset is None or r["dataset"] == dataset) and (model is None or r["model"] == model)
    ]
    upper_bounds = [
        UpperBoundRow(**r)
        for r in ub_raw
        if (dataset is None or r["dataset"] == dataset) and (model is None or r["model"] == model)
    ]
    return UncertaintyResponse(
        source_file=rel,
        generated_at=ts,
        summary=summary,
        per_run=per_run,
        calibration_curve=curve,
        lgbm_quantile_check=lgbm_q,
        above_cap=above_cap,
        upper_bounds=upper_bounds,
        binomial_noise_note="With n = 100 official test engines, 90% coverage estimates carry binomial SE of about ±3 to 5 percentage points.",
    )


def get_raw_by_bucket(dataset: str | None = None) -> RawByBucketResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    rb_raw, rel, ts = _read_csv("paper_raw_cov_bucket")
    ew_raw, _, _ = _read_csv("paper_val_cov_weighted")
    return RawByBucketResponse(
        source_file=rel,
        generated_at=ts,
        raw_by_bucket=[
            RawBucketRow(
                dataset=str(r["dataset"]),
                model=str(r["model"]),
                bucket=str(r["bucket"]),
                n_windows=int(float(r["n_windows"])),
                raw_coverage=float(r["raw_coverage"]),
                raw_width=float(r["raw_width"]),
            )
            for r in rb_raw
            if dataset is None or r["dataset"] == dataset
        ],
        val_engine_weighted=[
            EngineWeightedRow(**r) for r in ew_raw if dataset is None or r["dataset"] == dataset
        ],
    )


def get_unit_intervals(
    dataset: str, model: str, seed: int, unit: int, split: Literal["val", "test"] = "val"
) -> UnitIntervalsResponse:
    _validate_d_m_s(dataset, model, seed)
    p_iv, rel = _resolve_dynamic(f"results/phase6/predictions/{dataset}_{model}_{seed}.npz", "python tasks.py phase6")
    p_truth, _, _ = _resolve_whitelist(f"truth_{dataset}")
    zi = np.load(p_iv, allow_pickle=False)
    zt = np.load(p_truth, allow_pickle=False)

    if split == "val":
        units = zt["units_val"]
        avail = sorted({int(u) for u in units.tolist()})
        if unit not in avail:
            raise HTTPException(404, f"Validation unit {unit} not in {dataset}. Available: {avail}")
        mask = np.where(units == unit)[0]
        cycles = zt["end_val"][mask]
        order = np.argsort(cycles)
        indices = mask[order]
        suffix = "val"
        y_true = zt["y_val"]
    else:
        units = zt["test_units"]
        avail = sorted({int(u) for u in units.tolist()})
        if unit not in avail:
            raise HTTPException(404, f"Test unit {unit} not in {dataset}.")
        indices = np.where(units == unit)[0]
        cycles = None
        suffix = "test"
        y_true = zt["y_test_raw"]

    points = []
    for k, i in enumerate(indices):
        cyc = int(cycles[k]) if cycles is not None else None
        points.append(
            IntervalPoint(
                index=int(i),
                cycle=cyc,
                y_true=float(y_true[i]),
                center=float(zi[f"center_{suffix}"][i]),
                std=float(zi[f"std_{suffix}"][i]),
                lo_80=float(zi[f"lo_{suffix}_80"][i]),
                hi_80=float(zi[f"hi_{suffix}_80"][i]),
                lo_90=float(zi[f"lo_{suffix}_90"][i]),
                hi_90=float(zi[f"hi_{suffix}_90"][i]),
                lo_95=float(zi[f"lo_{suffix}_95"][i]),
                hi_95=float(zi[f"hi_{suffix}_95"][i]),
            )
        )
    return UnitIntervalsResponse(
        source_file=rel,
        generated_at=_mtime_iso(p_iv),
        dataset=dataset,
        model=model,
        seed=seed,
        unit=unit,
        split=split,
        available_units=avail,
        points=points,
    )


def get_attribution_global(dataset: str | None = None, model: str | None = None, seed: int | None = None) -> GlobalAttributionResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    if model is not None:
        _validate_d_m_s("FD001", model)
    if seed is not None:
        _validate_d_m_s("FD001", "gru", seed)
    raw, rel, ts = _read_csv("perm_importance")
    per_seed = [
        GlobalImportanceRow(**r)
        for r in raw
        if (dataset is None or r["dataset"] == dataset)
        and (model is None or r["model"] == model)
        and (seed is None or int(r["seed"]) == seed)
    ]
    df = pd.DataFrame([r.model_dump() for r in per_seed])
    agg: list[GlobalImportanceAggRow] = []
    if not df.empty:
        grp = (
            df.groupby(["dataset", "model", "feature", "kind"], as_index=False)["importance_mean"]
            .agg(["mean", "std"])
            .reset_index()
        )
        for _, g in grp.iterrows():
            sd = 0.0 if pd.isna(g["std"]) else float(g["std"])
            agg.append(
                GlobalImportanceAggRow(
                    dataset=str(g["dataset"]),
                    model=str(g["model"]),
                    feature=str(g["feature"]),
                    kind=str(g["kind"]),
                    importance_mean=float(g["mean"]),
                    seed_std=sd,
                )
            )
    return GlobalAttributionResponse(source_file=rel, generated_at=ts, per_seed=per_seed, seed_aggregated=agg)


def get_attribution_stability(dataset: str | None = None) -> StabilityResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    raw, rel, ts = _read_csv("stability")
    flags, _, _ = _read_json("stability_flags")
    rows = [StabilityRow(**r) for r in raw if dataset is None or r["dataset"] == dataset]
    f_out = {k: v for k, v in flags.items() if dataset is None or k == dataset}
    return StabilityResponse(
        source_file=rel,
        generated_at=ts,
        rows=rows,
        flags=f_out,
        note="LightGBM seed stability is 1.000 by construction (deterministic single seed run, not stochastic agreement).",
    )


def get_attribution_components(dataset: str | None = None, model: str | None = None) -> ComponentAttributionResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    if model is not None:
        _validate_d_m_s("FD001", model)
    raw, rel, ts = _read_csv("component_importance")
    sy, _, _ = _read_yaml_sanitized("sensor_yaml")
    low_conf = [k for k, v in sy.get("sensors", {}).items() if v.get("confidence") == "low"]
    rows = [
        ComponentImportanceRow(**r)
        for r in raw
        if (dataset is None or r["dataset"] == dataset) and (model is None or r["model"] == model)
    ]
    return ComponentAttributionResponse(
        source_file=rel,
        generated_at=ts,
        rows=rows,
        unreviewed_map=True,
        low_confidence_sensors=low_conf,
        warning=(
            "Sensor-to-component map is unreviewed; low-confidence sensors: "
            + ", ".join(low_conf)
            + ". Do not read Combustor importance as evidence of fuel-side degradation."
        ),
    )


def get_attribution_local(dataset: str | None = None, model: str | None = None) -> LocalAttributionResponse:
    if dataset is not None:
        _validate_d_m_s(dataset)
    if model is not None:
        _validate_d_m_s("FD001", model)
    raw, rel, ts = _read_csv("local_examples")
    rows = []
    for r in raw:
        if (dataset is None or r["dataset"] == dataset) and (model is None or r["model"] == model):
            dc = float(r["delta_cycles"])
            if dc < 0:
                direction = f"pushing predicted RUL up by {abs(dc):.1f} cycles"
            elif dc > 0:
                direction = f"pushing predicted RUL down by {abs(dc):.1f} cycles"
            else:
                direction = "neutral (0.0 cycles)"
            rows.append(LocalExampleRow(**r, direction_text=direction))
    return LocalAttributionResponse(
        source_file=rel,
        generated_at=ts,
        rows=rows,
        sign_convention="delta = prediction_with_feature_replaced_by_mean - original_prediction; negative delta means the feature was pushing RUL up.",
    )


def get_sensors() -> SensorsResponse:
    p_ref, rel, ts = _resolve_whitelist("sensor_ref_md")
    text = _read_text_utf8_fallback(p_ref)
    sy, _, _ = _read_yaml_sanitized("sensor_yaml")
    trends_raw, _, _ = _read_csv("sensor_trends")

    trends_by_sensor: dict[str, list[SensorTrendOut]] = {}
    for t in trends_raw:
        sid = str(t["sensor"])
        frac = float(t["frac_engines_rising"])
        hint = "rising" if frac >= 0.7 else ("falling" if frac <= 0.3 else "mixed / bimodal")
        trends_by_sensor.setdefault(sid, []).append(
            SensorTrendOut(
                dataset=str(t["dataset"]),
                spearman_vs_rul=float(t["spearman_vs_rul"]),
                median_change=float(t["median_change"]),
                frac_engines_rising=frac,
                n_engines=int(t["n_engines"]),
                direction_hint=hint,
            )
        )

    sensor_cfg = sy.get("sensors", {})
    low_conf = [k for k, v in sensor_cfg.items() if v.get("confidence") == "low"]

    sensors: list[SensorInfoRow] = []
    in_table = False
    for line in text.splitlines():
        if line.strip().startswith("| s"):
            in_table = True
            parts = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(parts) >= 5:
                sid, symbol, desc, unit, used = parts[:5]
                sc = sensor_cfg.get(sid, {})
                sensors.append(
                    SensorInfoRow(
                        sensor_id=sid,
                        symbol=symbol,
                        description=desc,
                        unit=unit,
                        used_by=used,
                        component=sc.get("component"),
                        mapping_confidence=sc.get("confidence"),
                        mapping_why=sc.get("why"),
                        trends=trends_by_sensor.get(sid, []),
                    )
                )
        elif in_table and not line.strip().startswith("|"):
            break

    return SensorsResponse(
        source_file=rel,
        generated_at=ts,
        sensors=sensors,
        unreviewed_map=True,
        low_confidence_sensors=low_conf,
    )


def get_kb_stats() -> KbStatsResponse:
    d, rel, ts = _read_json("kb_stats")
    return KbStatsResponse(
        source_file=rel,
        generated_at=ts,
        documents=int(d["documents"]),
        documents_local_only=int(d["documents_local_only"]),
        chunks=int(d["chunks"]),
        chunks_shared=int(d["chunks_shared"]),
        chunks_local_only=int(d["chunks_local_only"]),
        chunks_below_min_tokens=int(d["chunks_below_min_tokens"]),
        chunks_above_max_tokens=int(d["chunks_above_max_tokens"]),
        tokens_min=int(d["tokens_min"]),
        tokens_median=float(d["tokens_median"]),
        tokens_max=int(d["tokens_max"]),
        chunk_tokens={k: int(v) for k, v in d["chunk_tokens"].items()},
        chunks_per_document={k: int(v) for k, v in d["chunks_per_document"].items()},
        tag_coverage={k: int(v) for k, v in d["tag_coverage"].items()},
    )


def get_kb_documents() -> KbDocumentsResponse:
    p, rel, ts = _resolve_whitelist("sources_md")
    lines = _read_text_utf8_fallback(p).splitlines()
    docs: list[KbDocumentRow] = []
    for ln in lines:
        if not ln.startswith("|") or ln.startswith("| doc_id") or ln.startswith("|---"):
            continue
        parts = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(parts) < 11:
            continue
        redist = parts[8].lower().startswith("yes")
        docs.append(
            KbDocumentRow(
                doc_id=parts[0],
                title=parts[1],
                authors=parts[2],
                url=parts[3],
                license=parts[4],
                date_retrieved=parts[5],
                local_path=parts[6],
                doc_type=parts[7],
                redistribute=redist,
                included=parts[9],
                notes=parts[10],
                local_only=not redist,
            )
        )
    return KbDocumentsResponse(source_file=rel, generated_at=ts, documents=docs)


def get_retrieval_metrics() -> RetrievalMetricsResponse:
    m_raw, rel, ts = _read_csv("retrieval_metrics")
    p_raw, _, _ = _read_csv("retrieval_paired")
    r_json, _, _ = _read_json("retrieval_run")
    paired = [RetrievalPairedRow(**r) for r in p_raw]
    any_sig = any(r.ci_excludes_zero for r in paired)
    verdict = (
        "No paired bootstrap confidence interval excludes zero across the 20 draft queries; do not claim RRF wins over BM25 or dense."
        if not any_sig
        else "At least one paired interval excludes zero on the 20 draft queries (verify before generalizing)."
    )
    return RetrievalMetricsResponse(
        source_file=rel,
        generated_at=ts,
        metrics=[RetrievalMetricRow(**r) for r in m_raw],
        paired=paired,
        run_info=r_json,
        verdict=verdict,
    )


def get_retrieval_examples() -> RetrievalExamplesResponse:
    raw, rel, ts = _read_jsonl("retrieval_examples")
    examples = []
    for r in raw:
        item = dict(r)
        normalized_sensors = []
        for s in item.get("top_sensors", []):
            if isinstance(s, (list, tuple)) and len(s) >= 2:
                normalized_sensors.append(TopSensorDelta(feature=str(s[0]), delta_cycles=float(s[1])))
            elif isinstance(s, dict):
                normalized_sensors.append(TopSensorDelta(feature=str(s["feature"]), delta_cycles=float(s["delta_cycles"])))
        item["top_sensors"] = normalized_sensors
        examples.append(RetrievalExampleRow(**item))
    return RetrievalExamplesResponse(source_file=rel, generated_at=ts, examples=examples)


def get_retrieval_gold() -> RetrievalGoldResponse:
    q_raw, rel, ts = _read_jsonl("gold_retrieval")
    pool_raw, _, _ = _read_csv("gold_review_pool")
    questions = [GoldQuestionRow(**r) for r in q_raw]
    pool = [
        GoldPoolRow(
            qid=str(r["qid"]),
            query=str(r["query"]),
            chunk_id=str(r["chunk_id"]),
            found_by=str(r["found_by"]),
            text_start=str(r["text_start"]),
            relevant_yes_no=_s(r["relevant_yes_no"]) or None,
        )
        for r in pool_raw
    ]
    n_ver = sum(1 for q in questions if q.verified_by_human)
    return RetrievalGoldResponse(
        source_file=rel,
        generated_at=ts,
        total_questions=len(questions),
        n_verified_by_human=n_ver,
        questions=questions,
        review_pool=pool,
        warning=f"{n_ver} of {len(questions)} draft retrieval questions are verified by a human (known weakness: FD003 queries rarely retrieve the fan note).",
    )


def get_explanations_summary() -> ExplanationsSummaryResponse:
    raw, rel, ts = _read_csv("exp_summary_csv")
    fail_raw, _, _ = _read_jsonl("exp_failures")
    rows = [
        ExplanationSummaryRow(
            file=str(r["file"]),
            dataset=str(r["dataset"]),
            model=str(r["model"]),
            seed=int(r["seed"]),
            unit_id=int(r["unit_id"]),
            status=str(r["status"]),
            attempts=int(r["attempts"]),
            validator_passed=bool(r["validator_passed"]),
            n_findings=int(r["n_findings"]),
            n_citations=int(r["n_citations"]),
            errors=_s(r["errors"]) or None,
            provider=str(r["provider"]),
            llm_model=str(r["llm_model"]),
            prompt_version=str(r["prompt_version"]),
            latency_s=float(r["latency_s"]),
            summary=str(r["summary"]),
        )
        for r in raw
    ]
    counts_status: dict[str, int] = {}
    counts_prompt: dict[str, int] = {}
    for row in rows:
        counts_status[row.status] = counts_status.get(row.status, 0) + 1
        counts_prompt[row.prompt_version] = counts_prompt.get(row.prompt_version, 0) + 1

    # Hard Rule 5: NEVER expose results/phase10/summary.json pass_rate
    return ExplanationsSummaryResponse(
        source_file=rel,
        generated_at=ts,
        total_saved=len(rows),
        counts_by_status=counts_status,
        counts_by_prompt_version=counts_prompt,
        rows=rows,
        failures=[FailureLogRow(**f) for f in fail_raw],
        unseen_eval_note=(
            "10 of 10 unseen engines passed validator rules R1 to R7 under prompt explain_v4 "
            "(GRU, seed 42, n = 10; small sample on one model and seed — never generalize as 'reliable' or '100% pass')."
        ),
    )


def get_axis3(dataset: str | None = None) -> Axis3Response:
    if dataset is not None:
        _validate_d_m_s(dataset)
    s_raw, rel, ts = _read_csv("axis3_summary")
    p_raw, _, _ = _read_csv("axis3_paired")
    o_raw, _, _ = _read_csv("axis3_overlap")
    return Axis3Response(
        source_file=rel,
        generated_at=ts,
        summary=[Axis3SummaryRow(**r) for r in s_raw if dataset is None or r["dataset"] == dataset],
        paired=[Axis3PairedRow(**r) for r in p_raw if dataset is None or r["dataset"] == dataset],
        overlap=[Axis3OverlapRow(**r) for r in o_raw if dataset is None or r["dataset"] == dataset],
        circular_saturated_flag=True,
        warning="Automatic tag_precision is circular and near ceiling (~0.97–1.00); rely on blinded relevance judgments and sensor_hit@5 instead.",
    )


def get_relevance() -> RelevanceResponse:
    raw, rel, ts = _read_csv("relevance_summary")
    lbl_raw, _, _ = _read_csv("relevance_labels")
    n_hr = sum(1 for r in lbl_raw if "human_reviewed" in _s(r.get("notes")))
    return RelevanceResponse(
        source_file=rel,
        generated_at=ts,
        rows=[RelevanceSummaryRow(**r) for r in raw],
        n_human_reviewed=n_hr,
        total_pairs=len(lbl_raw),
        statement="Retrieval is almost always related (share >= 1 is high) but rarely sufficient on its own (share = 2 is low); no model ranking is claimed (n = 10 pairs per model).",
    )


def _runs_snapshot_path() -> Path:
    return _repo_root() / "src" / "engineiq" / "service" / "runs_metadata_snapshot.json"


def _load_runs_snapshot() -> tuple[list[dict[str, Any]], str, str] | None:
    snap = _runs_snapshot_path()
    if not snap.exists():
        return None
    data = json.loads(snap.read_text(encoding="utf-8"))
    gen_at = str(data.get("generated_at") or _mtime_iso(snap))
    src = f"{data.get('source_file', 'models_store/*/metadata.json')} (snapshot)"
    return list(data.get("runs", [])), src, gen_at


def get_runs() -> RunsResponse:
    ms_dir = _repo_root() / "models_store"
    raw_records: list[dict[str, Any]] = []
    source_file = "models_store/*/metadata.json"
    gen_at_override: str | None = None
    latest_mtime = 0

    if ms_dir.exists():
        for meta_path in sorted(ms_dir.rglob("metadata.json")):
            if "_smoke" in meta_path.parts:
                continue
            d = json.loads(meta_path.read_text(encoding="utf-8"))
            if d.get("smoke"):
                continue
            latest_mtime = max(latest_mtime, meta_path.stat().st_mtime_ns)
            raw_records.append(d)
    else:
        snap = _load_runs_snapshot()
        if snap is None:
            raise HTTPException(503, "Missing models_store/ directory. Run `python tasks.py phase4` to generate runs.")
        raw_records, source_file, gen_at_override = snap

    s1, _, _ = _read_json("split_FD001")
    s3, _, _ = _read_json("split_FD003")

    runs: list[RunMetadataRow] = []
    for d in raw_records:
        ds, mdl, seed = str(d["dataset"]), str(d["model"]), int(d["seed"])
        curve_path = _repo_root() / "results" / "phase4" / "training_logs" / f"{ds}_{mdl}_{seed}.csv"
        val_rmse_raw = d.get("best_val_rmse_cycles")
        if val_rmse_raw is None:
            val_rmse_raw = d.get("sanity_check_only", {}).get("val_rmse_capped")
        runs.append(
            RunMetadataRow(
                run_id=f"{ds}_{mdl}_{seed}",
                dataset=ds,
                model=mdl,
                seed=seed,
                n_features=int(d["n_features"]),
                n_engineered_features=int(d["n_engineered_features"]) if d.get("n_engineered_features") is not None else None,
                param_count=int(d["param_count"]) if d.get("param_count") is not None else None,
                best_epoch=int(d["best_epoch"]) if d.get("best_epoch") is not None else None,
                epochs_run=int(d["epochs_run"]) if d.get("epochs_run") is not None else None,
                best_iteration_point=int(d["best_iteration_point"]) if d.get("best_iteration_point") is not None else None,
                best_val_rmse_cycles=float(val_rmse_raw) if val_rmse_raw is not None else None,
                val_pred_std_cycles=float(d["val_pred_std_cycles"]),
                collapsed=bool(d.get("collapsed", False)),
                has_learning_curve=curve_path.exists(),
                git_sha=d.get("git_sha"),
                config_hash=d.get("config_hash"),
                data_checksum=d.get("data_checksum"),
                library_versions=dict(d.get("library_versions", {})),
            )
        )

    min_std = min((r.val_pred_std_cycles for r in runs), default=0.0)
    n_coll = sum(1 for r in runs if r.collapsed)
    gen_at = gen_at_override or (
        datetime.fromtimestamp(latest_mtime / 1e9, tz=timezone.utc).isoformat()
        if latest_mtime
        else datetime.now(tz=timezone.utc).isoformat()
    )
    return RunsResponse(
        source_file=source_file,
        generated_at=gen_at,
        runs=runs,
        min_val_pred_std_cycles=min_std,
        n_collapsed=n_coll,
        split_manifests={"FD001": s1, "FD003": s3},
        train_seconds_note="train_seconds is hidden because wall-clock timing includes laptop sleep intervals and is not a speed benchmark.",
    )


def get_training_curve(dataset: str, model: str, seed: int) -> TrainingCurveResponse:
    _validate_d_m_s(dataset, model, seed)
    if model == "lightgbm":
        meta_rel = f"models_store/{dataset}/{model}/{seed}/metadata.json"
        if (_repo_root() / meta_rel).exists():
            p_meta, rel = _resolve_dynamic(meta_rel, "python tasks.py phase4")
            ts = _mtime_iso(p_meta)
        else:
            snap = _load_runs_snapshot()
            if snap is None or not any(
                str(r.get("dataset")) == dataset and str(r.get("model")) == model and int(r.get("seed", -1)) == seed
                for r in snap[0]
            ):
                _resolve_dynamic(meta_rel, "python tasks.py phase4")
            rel = f"{meta_rel} (snapshot)"
            ts = snap[2]  # type: ignore[index]
        return TrainingCurveResponse(
            source_file=rel,
            generated_at=ts,
            dataset=dataset,
            model=model,
            seed=seed,
            has_epochs=False,
            epochs=[],
            note="LightGBM is tree-based (early stopping on validation pinball/MSE) and does not produce epoch-level neural loss CSVs.",
        )
    rel = f"results/phase4/training_logs/{dataset}_{model}_{seed}.csv"
    p, rel = _resolve_dynamic(rel, "python tasks.py phase4")
    rows = list(_cached_csv_records(str(p), p.stat().st_mtime_ns))
    epochs = [
        EpochPoint(
            epoch=int(r["epoch"]),
            train_loss=float(r["train_loss"]),
            val_loss=float(r["val_loss"]),
            val_rmse_cycles=float(r["val_rmse_cycles"]),
            val_pred_std_cycles=float(r["val_pred_std_cycles"]),
            lr=float(r["lr"]),
        )
        for r in rows
    ]
    return TrainingCurveResponse(source_file=rel, generated_at=_mtime_iso(p), dataset=dataset, model=model, seed=seed, has_epochs=True, epochs=epochs)


def get_config() -> ConfigResponse:
    cfg, rel, ts = _read_yaml_sanitized("base_yaml")
    return ConfigResponse(source_file=rel, generated_at=ts, config=cfg)


def get_verify() -> VerifyResponse:
    from engineiq.dashboard.data_access import verify_all_ui_files

    root = _repo_root()
    rows = verify_all_ui_files(root)
    files = [
        VerifyFileStatus(
            label=str(r["label"]),
            path=str(r["rel_path"]),
            status="OK" if r["exists"] else "MISSING",
            bytes=int(r["size_bytes"]),
            mtime_utc=str(r["mtime_utc"]) if r.get("mtime_utc") else None,
        )
        for r in rows
    ]
    n_ok = sum(1 for f in files if f.status == "OK")

    exp_dir = root / "results" / "phase10" / "explanations"
    n_exp = len(list(exp_dir.glob("*.json"))) if exp_dir.exists() else 0
    logs_dir = root / "results" / "phase4" / "training_logs"
    n_logs = len([p for p in logs_dir.glob("*.csv") if not p.name.startswith("smoke_")]) if logs_dir.exists() else 0

    chunks_p = root / "data" / "knowledge_base" / "processed" / "chunks.jsonl"
    chunks_local_p = root / "data" / "knowledge_base" / "processed" / "chunks_local.jsonl"
    n_shared = len([ln for ln in chunks_p.read_text(encoding="utf-8").splitlines() if ln.strip()]) if chunks_p.exists() else 0
    n_local = len([ln for ln in chunks_local_p.read_text(encoding="utf-8").splitlines() if ln.strip()]) if chunks_local_p.exists() else 0

    dv_p = root / "results" / "phase1" / "dataset_verification.json"
    dv = json.loads(dv_p.read_text(encoding="utf-8")) if dv_p.exists() else {}
    openapi_v4 = (root / "docs" / "openapi_v0.4.0.json").exists()

    return VerifyResponse(
        source_file="src/engineiq/dashboard/data_access.py",
        generated_at=datetime.now(tz=timezone.utc).isoformat(),
        files=files,
        n_ok=n_ok,
        n_total=len(files),
        kb_chunks=n_shared + n_local,
        kb_chunks_shared=n_shared,
        kb_chunks_local=n_local,
        saved_explanations=n_exp,
        training_logs=n_logs,
        openapi_v4_present=openapi_v4,
        api_version="0.4.0",
        api_status="ok",
        data_fingerprint=dv,
        test_suite_note="Baseline test count before UI v2 additions: 117 passed (run `python tasks.py test` locally for live test verification).",
    )


def list_figures() -> FiguresListResponse:
    figs: list[FigureMeta] = []
    latest = 0
    for fid, (rel, title, _) in FIGURE_WHITELIST.items():
        p = _repo_root() / rel
        if p.exists():
            latest = max(latest, p.stat().st_mtime_ns)
            figs.append(FigureMeta(id=fid, title=title, source_file=rel, generated_at=_mtime_iso(p)))
    gen_at = datetime.fromtimestamp(latest / 1e9, tz=timezone.utc).isoformat() if latest else datetime.now(tz=timezone.utc).isoformat()
    return FiguresListResponse(source_file="results/phase5/figures, results/phase6", generated_at=gen_at, figures=figs)


def resolve_figure_file(figure_id: str) -> tuple[Path, str]:
    if figure_id not in FIGURE_WHITELIST:
        raise HTTPException(404, f"Unknown figure id '{figure_id}'.")
    rel, _, cmd = FIGURE_WHITELIST[figure_id]
    p, rel = _resolve_dynamic(rel, cmd)
    return p, rel


# ---------------------------------------------------------------------------
# Write endpoints (Section 5.3)
# ---------------------------------------------------------------------------


def _spot_rows(raw: list[dict[str, Any]]) -> list[SpotCheckRow]:
    out = []
    for r in raw:
        ra = _s(r.get("reasoning_acceptable"))
        if ra == "nan":
            ra = ""
        nt = _s(r.get("notes"))
        if nt == "nan":
            nt = ""
        out.append(
            SpotCheckRow(
                file=str(r["file"]),
                dataset=str(r["dataset"]),
                model=str(r["model"]),
                unit_id=int(r["unit_id"]),
                status=str(r["status"]),
                summary=str(r["summary"]),
                citations_valid=str(r["citations_valid"]),
                reasoning_acceptable=ra,
                notes=nt,
            )
        )
    return out


def get_spot_check() -> SpotCheckListResponse:
    raw, rel, ts = _read_csv("spot_check")
    rows = _spot_rows(raw)
    n_rated = sum(1 for r in rows if r.reasoning_acceptable in ("yes", "no"))
    return SpotCheckListResponse(source_file=rel, generated_at=ts, n_rated=n_rated, total=len(rows), rows=rows)


def update_spot_check(req: SpotCheckUpdateRequest) -> SpotCheckUpdateResponse:
    with _WRITE_LOCK:
        p, rel, _ = _resolve_whitelist("spot_check")
        df = pd.read_csv(p, dtype=str, keep_default_na=False)
        matches = df.index[df["file"] == req.file].tolist()
        if not matches:
            raise HTTPException(404, f"Spot-check row not found for file='{req.file}'.")
        backup = p.parent / "spot_check_before_edit.csv"
        if not backup.exists():
            shutil.copy2(p, backup)
        idx = matches[0]
        df.at[idx, "reasoning_acceptable"] = req.reasoning_acceptable
        df.at[idx, "notes"] = req.notes.strip()
        df.to_csv(p, index=False)
        _cached_csv_records.cache_clear()
        raw_after = list(_cached_csv_records(str(p), p.stat().st_mtime_ns))
        rows = _spot_rows(raw_after)
        updated = next(r for r in rows if r.file == req.file)
        n_rated = sum(1 for r in rows if r.reasoning_acceptable in ("yes", "no"))
        return SpotCheckUpdateResponse(
            source_file=rel,
            generated_at=_mtime_iso(p),
            row=updated,
            n_rated=n_rated,
            total=len(rows),
        )


def _relevance_rows(raw: list[dict[str, Any]]) -> list[RelevanceLabelRow]:
    return [
        RelevanceLabelRow(
            dataset=str(r["dataset"]),
            model=str(r["model"]),
            unit=int(r["unit"]),
            query=str(r["query"]),
            chunk_id=str(r["chunk_id"]),
            chunk_text=str(r["chunk_text"]),
            label_0_1_2=int(r["label_0_1_2"]),
            notes="" if _s(r.get("notes")) == "nan" else _s(r.get("notes")),
        )
        for r in raw
    ]


def get_relevance_labels() -> RelevanceLabelsListResponse:
    raw, rel, ts = _read_csv("relevance_labels")
    rows = _relevance_rows(raw)
    n_hr = sum(1 for r in rows if "human_reviewed" in r.notes)
    return RelevanceLabelsListResponse(source_file=rel, generated_at=ts, n_human_reviewed=n_hr, total=len(rows), rows=rows)


def update_relevance_label(req: RelevanceLabelUpdateRequest) -> RelevanceLabelUpdateResponse:
    with _WRITE_LOCK:
        p, rel, _ = _resolve_whitelist("relevance_labels")
        df = pd.read_csv(p, dtype=str, keep_default_na=False)
        mask = (
            (df["dataset"] == req.dataset)
            & (df["model"] == req.model)
            & (df["unit"] == str(req.unit))
            & (df["chunk_id"] == req.chunk_id)
        )
        matches = df.index[mask].tolist()
        if not matches:
            raise HTTPException(
                404,
                f"Relevance row not found for dataset={req.dataset}, model={req.model}, unit={req.unit}, chunk_id={req.chunk_id}.",
            )
        backup = p.parent / "relevance_labels_before_edit.csv"
        backup_created: str | None = None
        if not backup.exists():
            shutil.copy2(p, backup)
            backup_created = str(backup.relative_to(_repo_root()).as_posix())
        idx = matches[0]
        old_label = str(df.at[idx, "label_0_1_2"]).strip()
        old_notes = str(df.at[idx, "notes"]).strip()
        new_label = str(req.label_0_1_2)
        req_notes = req.notes.strip()
        changed = (old_label != new_label) or (req_notes != old_notes)
        df.at[idx, "label_0_1_2"] = new_label
        if changed:
            if not req_notes or req_notes == old_notes:
                df.at[idx, "notes"] = "human_reviewed"
            elif "human_reviewed" in req_notes:
                df.at[idx, "notes"] = req_notes
            else:
                df.at[idx, "notes"] = f"human_reviewed: {req_notes}"
        else:
            df.at[idx, "notes"] = req_notes

        df.to_csv(p, index=False)
        _cached_csv_records.cache_clear()
        raw_after = list(_cached_csv_records(str(p), p.stat().st_mtime_ns))
        rows = _relevance_rows(raw_after)
        updated = next(
            r
            for r in rows
            if r.dataset == req.dataset and r.model == req.model and r.unit == req.unit and r.chunk_id == req.chunk_id
        )
        n_hr = sum(1 for r in rows if "human_reviewed" in r.notes)
        return RelevanceLabelUpdateResponse(
            source_file=rel,
            generated_at=_mtime_iso(p),
            row=updated,
            backup_file=backup_created or str(backup.relative_to(_repo_root()).as_posix()),
            n_human_reviewed=n_hr,
            total=len(rows),
        )


def rerun_relevance_eval() -> RelevanceResponse:
    if not _RERUN_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Relevance evaluation rerun is already in progress.")
    try:
        from engineiq.config import load_settings
        from engineiq.rag.eval_relevance import summarise_labels

        p_labels, _, _ = _resolve_whitelist("relevance_labels")
        p_out, _, _ = _resolve_whitelist("relevance_summary")
        cfg = load_settings()
        df = pd.read_csv(p_labels)
        summary_df = summarise_labels(df, int(cfg.evaluation["bootstrap_resamples"]), int(cfg.seed))
        summary_df.to_csv(p_out, index=False, float_format="%.4f")
        _cached_csv_records.cache_clear()
        return get_relevance()
    finally:
        _RERUN_LOCK.release()


def compute_etag(payload_bytes: bytes) -> str:
    return f'"{hashlib.sha256(payload_bytes).hexdigest()[:16]}"'
