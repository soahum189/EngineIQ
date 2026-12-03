"""Tests for EngineIQ Results API v0.4.0 (Section 5 read/write, security, OpenAPI snapshot)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import engineiq.service.results_store as store
from engineiq.service.app import app

client = TestClient(app)


def test_openapi_v040_snapshot() -> None:
    snap_path = store.REPO_ROOT / "docs" / "openapi_v0.4.0.json"
    assert snap_path.exists(), "docs/openapi_v0.4.0.json must exist"
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    live = app.openapi()
    assert live["info"]["version"] == "0.4.0"
    assert snap["info"]["version"] == "0.4.0"
    assert sorted(live["paths"].keys()) == sorted(snap["paths"].keys())


def test_all_read_endpoints_real_data() -> None:
    endpoints = [
        "/v1/meta",
        "/v1/results/overview",
        "/v1/results/report",
        "/v1/results/accuracy?dataset=FD001&label=raw",
        "/v1/results/accuracy/pairwise?dataset=FD001&split=test_raw",
        "/v1/results/predictions/FD001/gru/42?split=test",
        "/v1/results/predictions/FD001/gru/42?split=val",
        "/v1/results/worst-engines?dataset=FD001",
        "/v1/results/uncertainty?dataset=FD001&split=test_raw&level=0.9",
        "/v1/results/uncertainty/raw-by-bucket",
        "/v1/results/intervals/FD001/gru/42/1?split=val",
        "/v1/results/intervals/FD001/gru/42/10?split=test",
        "/v1/results/attribution/global?dataset=FD001&model=gru",
        "/v1/results/attribution/stability",
        "/v1/results/attribution/components?dataset=FD001",
        "/v1/results/attribution/local?dataset=FD001",
        "/v1/sensors",
        "/v1/kb/stats",
        "/v1/kb/documents",
        "/v1/results/retrieval/metrics",
        "/v1/results/retrieval/examples",
        "/v1/results/retrieval/gold",
        "/v1/results/explanations/summary",
        "/v1/results/axis3",
        "/v1/results/relevance",
        "/v1/results/runs",
        "/v1/results/training-curves/FD001/gru/42",
        "/v1/results/training-curves/FD001/lightgbm/42",
        "/v1/config",
        "/v1/verify",
        "/v1/figures",
        "/v1/spot-check",
        "/v1/relevance-labels",
    ]
    for ep in endpoints:
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} returned {r.status_code}: {r.text}"
        body = r.json()
        assert "source_file" in body and "generated_at" in body
        if ep not in ("/v1/results/relevance", "/v1/verify", "/v1/spot-check", "/v1/relevance-labels"):
            assert "ETag" in r.headers
            assert "max-age=" in r.headers.get("Cache-Control", "")


def test_overview_honesty_and_sanity_anchors() -> None:
    ov = client.get("/v1/results/overview").json()
    assert "not distinguishable" in ov["headline"].lower()
    assert ov["kpis"]["runs"] == 40
    assert ov["kpis"]["kb_chunks"] == 162

    acc = client.get("/v1/results/accuracy?dataset=FD001&label=raw").json()
    gru_test = [r for r in acc["summary"] if r["model"] == "gru" and r["split"] == "test_raw"][0]
    assert gru_test["rmse_mean"] == pytest.approx(14.8322, abs=0.01)

    kb_docs = client.get("/v1/kb/documents").json()
    assert len(kb_docs["documents"]) == 13
    assert sum(1 for d in kb_docs["documents"] if d["local_only"]) == 2

    exp_sum = client.get("/v1/results/explanations/summary").json()
    assert "pass_rate" not in exp_sum
    assert exp_sum["total_saved"] == 17

    runs = client.get("/v1/results/runs").json()
    assert len(runs["runs"]) == 40
    assert all("train_seconds" not in r for r in runs["runs"])

    fig = client.get("/v1/figures/calibration_FD001")
    assert fig.status_code == 200
    assert fig.headers["content-type"].startswith("image/png")


def test_predictions_server_downsampling() -> None:
    r = client.get("/v1/results/predictions/FD001/gru/42?split=val&max_points=200")
    assert r.status_code == 200
    b = r.json()
    assert b["total_points"] == 3490
    assert b["returned_points"] == 200
    assert b["downsampled"] is True
    assert len(b["points"]) == 200


def test_no_file_path_accepted_and_404_on_unknown_ids() -> None:
    bad_requests = [
        "/v1/results/predictions/..%2F..%2Fetc/gru/42",
        "/v1/results/predictions/FD001/../../etc/42",
        "/v1/results/predictions/FD001/gru/999",
        "/v1/results/intervals/FD001/gru/42/9999?split=val",
        "/v1/results/training-curves/FD999/gru/42",
        "/v1/figures/..%2F..%2FRESULTS.md",
        "/v1/figures/nonexistent_png",
    ]
    for url in bad_requests:
        r = client.get(url)
        assert r.status_code in (404, 422), f"Expected 404/422 for {url}, got {r.status_code}"


def test_missing_file_returns_503_with_task_hint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(store, "_repo_root", lambda: tmp_path)
    r = client.get("/v1/results/overview")
    assert r.status_code == 503
    assert "python tasks.py phase12" in r.json()["detail"]


def test_spot_check_and_relevance_writes_isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "results" / "phase10").mkdir(parents=True)
    (tmp_path / "results" / "phase11").mkdir(parents=True)
    (tmp_path / "data" / "knowledge_base").mkdir(parents=True)
    (tmp_path / "configs").mkdir(parents=True)

    shutil.copy2(store.REPO_ROOT / "results" / "phase10" / "spot_check.csv", tmp_path / "results" / "phase10" / "spot_check.csv")
    shutil.copy2(store.REPO_ROOT / "data" / "knowledge_base" / "relevance_labels.csv", tmp_path / "data" / "knowledge_base" / "relevance_labels.csv")
    shutil.copy2(store.REPO_ROOT / "results" / "phase11" / "relevance_summary.csv", tmp_path / "results" / "phase11" / "relevance_summary.csv")
    shutil.copy2(store.REPO_ROOT / "configs" / "base.yaml", tmp_path / "configs" / "base.yaml")

    monkeypatch.setattr(store, "_repo_root", lambda: tmp_path)
    store._cached_csv_records.cache_clear()

    # Invalid enum rejected
    bad = client.put("/v1/spot-check", json={"file": "FD001_gru_42_10.json", "reasoning_acceptable": "maybe", "notes": ""})
    assert bad.status_code == 422

    # Valid spot-check write
    ok_sc = client.put("/v1/spot-check", json={"file": "FD001_gru_42_10.json", "reasoning_acceptable": "yes", "notes": "clear"})
    assert ok_sc.status_code == 200
    assert ok_sc.json()["row"]["reasoning_acceptable"] == "yes"
    assert ok_sc.json()["n_rated"] == 1
    assert (tmp_path / "results" / "phase10" / "spot_check_before_edit.csv").exists()

    # Relevance write creates relevance_labels_before_edit.csv and sets human_reviewed
    labels = client.get("/v1/relevance-labels").json()["rows"]
    target = labels[0]
    new_lbl = 0 if target["label_0_1_2"] != 0 else 1
    ok_rl = client.put(
        "/v1/relevance-labels",
        json={
            "dataset": target["dataset"],
            "model": target["model"],
            "unit": target["unit"],
            "chunk_id": target["chunk_id"],
            "label_0_1_2": new_lbl,
            "notes": "",
        },
    )
    assert ok_rl.status_code == 200
    body = ok_rl.json()
    assert body["row"]["label_0_1_2"] == new_lbl
    assert body["row"]["notes"] == "human_reviewed"
    assert (tmp_path / "data" / "knowledge_base" / "relevance_labels_before_edit.csv").exists()
    # Other rows unchanged
    after_rows = client.get("/v1/relevance-labels").json()["rows"]
    assert after_rows[1] == labels[1]

    # Rerun relevance eval on tmp_path
    rerun = client.post("/v1/relevance/rerun")
    assert rerun.status_code == 200
    assert rerun.json()["n_human_reviewed"] == 1
    assert len(rerun.json()["rows"]) == 36

    # Verify lock conflict returns 409 when held
    assert store._RERUN_LOCK.acquire(blocking=False)
    try:
        conflict = client.post("/v1/relevance/rerun")
        assert conflict.status_code == 409
    finally:
        store._RERUN_LOCK.release()
