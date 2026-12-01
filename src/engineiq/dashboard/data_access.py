"""Read-only saved-results access and controlled CSV writers for the EngineIQ UI.

Every number displayed in the UI comes from files under ``results/``, ``configs/``,
``data/knowledge_base/``, or the live FastAPI service. Missing files return a clear
missing-path error instead of crashing or inventing values.
"""
from __future__ import annotations

import io
import json
import shutil
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]

MODEL_ORDER = ["lstm", "gru", "cnn_lstm", "lightgbm"]
MODEL_LABELS = {
    "lstm": "LSTM",
    "gru": "GRU",
    "cnn_lstm": "CNN-LSTM",
    "lightgbm": "LightGBM",
}


@dataclass(frozen=True)
class LoadResult:
    data: Any
    error: str | None = None
    path: Path | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.data is not None


def repo_root(root: Path | None = None) -> Path:
    return Path(root) if root is not None else REPO_ROOT


def read_text_utf8_fallback(path: Path) -> LoadResult:
    """Read text as UTF-8, falling back to cp1252 then utf-8(replace)."""
    if not path.exists():
        return LoadResult(None, f"file not found: {path}", path)
    raw = path.read_bytes()
    for enc in ("utf-8", "cp1252"):
        try:
            return LoadResult(raw.decode(enc), None, path)
        except UnicodeDecodeError:
            continue
    return LoadResult(raw.decode("utf-8", errors="replace"), None, path)


def read_csv_safe(path: Path, **kwargs: Any) -> LoadResult:
    if not path.exists():
        return LoadResult(None, f"file not found: {path}", path)
    try:
        df = pd.read_csv(path, encoding="utf-8", **kwargs)
        return LoadResult(df, None, path)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="cp1252", **kwargs)
        return LoadResult(df, None, path)
    except Exception as e:
        return LoadResult(None, f"failed to read {path}: {e}", path)


def read_json_safe(path: Path) -> LoadResult:
    res = read_text_utf8_fallback(path)
    if not res.ok:
        return res
    try:
        return LoadResult(json.loads(res.data), None, path)
    except Exception as e:
        return LoadResult(None, f"failed to parse JSON {path}: {e}", path)


def read_jsonl_safe(path: Path) -> LoadResult:
    res = read_text_utf8_fallback(path)
    if not res.ok:
        return res
    rows = []
    try:
        for line in res.data.splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return LoadResult(rows, None, path)
    except Exception as e:
        return LoadResult(None, f"failed to parse JSONL {path}: {e}", path)


def read_yaml_safe(path: Path) -> LoadResult:
    res = read_text_utf8_fallback(path)
    if not res.ok:
        return res
    try:
        return LoadResult(yaml.safe_load(res.data), None, path)
    except Exception as e:
        return LoadResult(None, f"failed to parse YAML {path}: {e}", path)


def file_mtime_iso(path: Path) -> str | None:
    if not path.exists():
        return None
    ts = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
    return ts.strftime("%Y-%m-%d %H:%M:%S UTC")


def list_training_logs(root: Path | None = None, include_smoke: bool = False) -> list[Path]:
    base = repo_root(root) / "results" / "phase4" / "training_logs"
    if not base.exists():
        return []
    logs = sorted(base.glob("*.csv"))
    if not include_smoke:
        logs = [p for p in logs if not p.name.startswith("smoke_")]
    return logs


def list_saved_explanations(root: Path | None = None) -> list[dict[str, Any]]:
    exp_dir = repo_root(root) / "results" / "phase10" / "explanations"
    if not exp_dir.exists():
        return []
    items: list[dict[str, Any]] = []
    for p in sorted(exp_dir.glob("*.json")):
        res = read_json_safe(p)
        if not res.ok:
            continue
        rec = res.data
        llm = rec.get("llm", {})
        items.append({
            "file": p.name,
            "path": str(p),
            "dataset": rec.get("dataset"),
            "model": rec.get("model"),
            "seed": rec.get("seed"),
            "unit_id": rec.get("unit_id"),
            "status": rec.get("status"),
            "prompt_version": llm.get("prompt_version"),
            "validator_passed": rec.get("validator", {}).get("passed"),
            "attempts": rec.get("validator", {}).get("attempts"),
            "rul_pred": rec.get("rul_pred"),
        })
    return items


def load_saved_explanation(
    dataset: str, model: str, seed: int, unit_id: int, root: Path | None = None
) -> LoadResult:
    p = repo_root(root) / "results" / "phase10" / "explanations" / f"{dataset}_{model}_{seed}_{unit_id}.json"
    return read_json_safe(p)


def _conformal_q(lo: np.ndarray, hi: np.ndarray, y: np.ndarray, level: float) -> float:
    """Split-conformal margin (pure NumPy so the dashboard needs no PyTorch)."""
    scores = np.maximum(lo - y, y - hi)
    n = len(scores)
    k = int(np.ceil((n + 1) * level))
    return float(np.sort(scores)[min(k, n) - 1])


def load_saved_test_predictions_for_engine(
    dataset: str, unit_id: int, root: Path | None = None
) -> LoadResult:
    """Load saved Phase 5 & Phase 6 test predictions across all models/seeds for one official test engine."""
    r = repo_root(root)
    truth_path = r / "results" / "phase5" / "predictions" / f"truth_{dataset}.npz"
    if not truth_path.exists():
        return LoadResult(None, f"file not found: {truth_path}", truth_path)

    truth = np.load(truth_path)
    test_units = np.asarray(truth["test_units"])
    idx = np.where(test_units == unit_id)[0]
    if len(idx) == 0:
        return LoadResult(None, f"unit {unit_id} not found in {dataset} test_units", truth_path)
    i = int(idx[0])
    true_raw = float(truth["y_test_raw"][i])
    true_capped = float(truth["y_test_capped"][i])

    rows = []
    for model in MODEL_ORDER:
        for seed in (42, 43, 44, 45, 46):
            p5 = r / "results" / "phase5" / "predictions" / f"{dataset}_{model}_{seed}.npz"
            p6 = r / "results" / "phase6" / "predictions" / f"{dataset}_{model}_{seed}.npz"
            if not p5.exists():
                continue
            z5 = np.load(p5)
            pred = float(z5["test"][i])
            lo_c, hi_c = None, None
            if p6.exists():
                z6 = np.load(p6)
                q = _conformal_q(z6["lo_val_90"], z6["hi_val_90"], truth["y_val"], 0.90)
                lo_c = min(max(0.0, float(z6["lo_test_90"][i]) - q), pred)
                hi_c = max(float(z6["hi_test_90"][i]) + q, pred)
            rows.append({
                "dataset": dataset,
                "model": model,
                "model_label": MODEL_LABELS.get(model, model),
                "seed": seed,
                "unit_id": unit_id,
                "rul_pred": pred,
                "rul_lo": lo_c,
                "rul_hi": hi_c,
                "true_rul_raw": true_raw,
                "true_rul_capped": true_capped,
            })
    return LoadResult(pd.DataFrame(rows), None, truth_path)


def load_saved_occlusion_for_engine(
    dataset: str, model: str, seed: int, unit_id: int, root: Path | None = None
) -> LoadResult:
    p = repo_root(root) / "results" / "phase11" / "occlusion" / f"{model}_seed{seed}.csv"
    res = read_csv_safe(p)
    if not res.ok:
        return res
    df = res.data
    sub = df[(df["dataset"] == dataset) & (df["unit"] == unit_id)].sort_values("rank")
    return LoadResult(sub, None, p)


def load_kb_chunks_safe(root: Path | None = None) -> LoadResult:
    kb_dir = repo_root(root) / "data" / "knowledge_base"
    proc = kb_dir / "processed"
    if not proc.exists():
        return LoadResult(None, f"directory not found: {proc}", proc)
    try:
        from engineiq.rag.index import load_chunks

        chunks = load_chunks(kb_dir, include_local=True)
        return LoadResult(chunks, None, proc)
    except Exception as e:
        return LoadResult(None, f"failed to load chunks from {proc}: {e}", proc)


def available_models_with_predictions(dataset: str, root: Path | None = None) -> list[str]:
    p5 = repo_root(root) / "results" / "phase5" / "predictions"
    if not p5.exists():
        return []
    found = []
    for m in MODEL_ORDER:
        if (p5 / f"{dataset}_{m}_42.npz").exists():
            found.append(m)
    return found


def save_spot_check(df: pd.DataFrame, path: Path) -> Path:
    """Save human spot-check ratings back to results/phase10/spot_check.csv (UTF-8)."""
    if path.name != "spot_check.csv":
        raise ValueError(f"Refusing to write to {path}: only spot_check.csv is writable here.")
    out = df.copy()
    if "reasoning_acceptable" in out.columns:
        cleaned = []
        for val in out["reasoning_acceptable"]:
            if pd.isna(val):
                cleaned.append("")
            else:
                s = str(val).strip().lower()
                if s not in ("", "yes", "no"):
                    raise ValueError(f"reasoning_acceptable must be '', 'yes', or 'no'; got {val!r}")
                cleaned.append(s)
        out["reasoning_acceptable"] = cleaned
    if "notes" in out.columns:
        out["notes"] = out["notes"].fillna("").astype(str)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, encoding="utf-8")
    return path


def save_relevance_labels(df: pd.DataFrame, path: Path) -> tuple[Path, Path | None]:
    """Save human relevance labels (0, 1, or 2) with one-time backup before first edit."""
    if path.name != "relevance_labels.csv":
        raise ValueError(f"Refusing to write to {path}: only relevance_labels.csv is writable here.")
    out = df.copy()
    cleaned: list[Any] = []
    for val in out["label_0_1_2"]:
        if pd.isna(val) or str(val).strip() == "":
            cleaned.append("")
        else:
            try:
                iv = int(float(str(val).strip()))
            except ValueError as e:
                raise ValueError(f"label_0_1_2 must be empty, 0, 1, or 2; got {val!r}") from e
            if iv not in (0, 1, 2):
                raise ValueError(f"label_0_1_2 must be 0, 1, or 2; got {iv}")
            cleaned.append(iv)
    out["label_0_1_2"] = cleaned
    if "notes" in out.columns:
        out["notes"] = out["notes"].fillna("").astype(str)

    backup_created: Path | None = None
    backup_path = path.parent / "relevance_labels_before_edit.csv"
    if path.exists() and not backup_path.exists():
        shutil.copy2(path, backup_path)
        backup_created = backup_path

    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, encoding="utf-8")
    return path, backup_created


def build_results_zip(root: Path | None = None) -> bytes:
    """Create an in-memory ZIP containing all CSV tables and PNG figures under results/."""
    r = repo_root(root)
    res_dir = r / "results"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if res_dir.exists():
            for ext in ("*.csv", "*.png"):
                for p in sorted(res_dir.rglob(ext)):
                    zf.write(p, arcname=p.relative_to(r).as_posix())
        for doc in ("RESULTS.md", "LIMITATIONS.md"):
            dp = r / doc
            if dp.exists():
                zf.write(dp, arcname=doc)
    return buf.getvalue()


REQUIRED_UI_FILES: list[tuple[str, str]] = [
    ("Overview results markdown", "RESULTS.md"),
    ("Limitations markdown", "LIMITATIONS.md"),
    ("Base configuration", "configs/base.yaml"),
    ("Split manifest FD001", "results/phase3/split_manifest_FD001.json"),
    ("Split manifest FD003", "results/phase3/split_manifest_FD003.json"),
    ("Accuracy table", "results/phase5/accuracy_table.csv"),
    ("Pairwise bootstrap tests", "results/phase5/pairwise_tests.csv"),
    ("Per-run metrics", "results/phase5/per_run_metrics.csv"),
    ("FD001 error vs RUL figure", "results/phase5/figures/FD001_error_vs_rul_test.png"),
    ("FD001 residuals figure", "results/phase5/figures/FD001_residuals_val.png"),
    ("FD001 scatter figure", "results/phase5/figures/FD001_scatter_test.png"),
    ("FD001 trajectories figure", "results/phase5/figures/FD001_trajectories_val.png"),
    ("FD003 error vs RUL figure", "results/phase5/figures/FD003_error_vs_rul_test.png"),
    ("FD003 residuals figure", "results/phase5/figures/FD003_residuals_val.png"),
    ("FD003 scatter figure", "results/phase5/figures/FD003_scatter_test.png"),
    ("FD003 trajectories figure", "results/phase5/figures/FD003_trajectories_val.png"),
    ("Uncertainty table", "results/phase6/uncertainty_table.csv"),
    ("Calibration curve data", "results/phase6/calibration_curve.csv"),
    ("Calibration figure FD001", "results/phase6/calibration_FD001.png"),
    ("Calibration figure FD003", "results/phase6/calibration_FD003.png"),
    ("Permutation importance", "results/phase7/permutation_importance.csv"),
    ("Attribution rank stability", "results/phase7/stability.csv"),
    ("Component importance", "results/phase7/component_importance.csv"),
    ("Local occlusion examples", "results/phase7/local_examples.csv"),
    ("KB stats", "results/phase8/kb_stats.json"),
    ("Retrieval metrics", "results/phase9/retrieval_metrics.csv"),
    ("Retrieval paired tests", "results/phase9/retrieval_paired.csv"),
    ("Example retrievals", "results/phase9/example_retrievals.jsonl"),
    ("Phase 10 summary", "results/phase10/summary.csv"),
    ("Phase 10 failures", "results/phase10/failures.jsonl"),
    ("Phase 10 spot-check sheet", "results/phase10/spot_check.csv"),
    ("Relevance summary", "results/phase11/relevance_summary.csv"),
    ("Axis 3 summary", "results/phase11/axis3_summary.csv"),
    ("Axis 3 paired tests", "results/phase11/axis3_paired.csv"),
    ("Axis 3 evidence overlap", "results/phase11/axis3_overlap.csv"),
    ("Three-axis summary table", "results/phase12/three_axis.csv"),
    ("Axis 1 verdicts", "results/phase12/axis1_verdicts.csv"),
    ("Paper dataset counts", "results/paper/counts.csv"),
    ("Paper LightGBM quantile check", "results/paper/lgbm_quantile_check.csv"),
    ("Paper LightGBM best iterations", "results/paper/lgbm_best_iterations.csv"),
    ("Paper raw coverage by bucket", "results/paper/raw_coverage_by_bucket.csv"),
    ("Paper test coverage above cap", "results/paper/test_coverage_above_cap.csv"),
    ("Paper test error by bucket", "results/paper/test_error_by_bucket.csv"),
    ("Relevance labels CSV", "data/knowledge_base/relevance_labels.csv"),
]


def verify_all_ui_files(root: Path | None = None) -> list[dict[str, Any]]:
    r = repo_root(root)
    rows = []
    for label, rel in REQUIRED_UI_FILES:
        p = r / rel
        exists = p.exists()
        rows.append({
            "label": label,
            "rel_path": rel,
            "abs_path": str(p),
            "exists": exists,
            "mtime_utc": file_mtime_iso(p) or "missing",
            "size_bytes": p.stat().st_size if exists else 0,
        })
    return rows
