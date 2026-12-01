"""Tests for additive FastAPI endpoints used by the UI."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

import engineiq.service.app as svc

client = TestClient(svc.app)


@pytest.fixture()
def isolated_exp_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(svc, "_explanation_dir", lambda: tmp_path)
    return tmp_path


def test_list_and_get_saved_explanations(isolated_exp_dir):
    assert client.get("/v1/explanations").json() == {"items": []}

    pred = client.post("/v1/predict", json={"dataset": "FD001", "model": "gru", "unit_id": 34}).json()
    rec = {
        "dataset": "FD001",
        "model": "gru",
        "seed": 42,
        "unit_id": 34,
        "rul_pred": pred["rul_pred"],
        "status": "ok",
        "summary": "Critical, predicted RUL as given.",
        "findings": [{"claim": "s11 drives prediction.", "citations": ["sensor_reference-0001"]}],
        "caveats": ["Simulated data."],
        "citations": [{
            "chunk_id": "sensor_reference-0001",
            "doc_id": "sensor_reference",
            "title": "EngineIQ sensor reference",
            "page": None,
            "license": "project-authored",
            "source_url": "(project-authored)",
        }],
        "retrieved": [{"chunk_id": "sensor_reference-0001", "score": 0.03, "dense_rank": 1, "bm25_rank": 2}],
        "queries": ["FD001 Critical s11"],
        "validator": {"passed": True, "errors": [], "attempts": 1},
        "llm": {
            "provider": "ollama",
            "model": "qwen2.5:7b",
            "prompt_version": "explain_v4@eeccb2bc63ac",
            "latency_s": 42.1,
            "generated_at": "2026-11-30T00:00:00+00:00",
        },
        "disclaimer": "Research prototype.",
    }
    (isolated_exp_dir / "FD001_gru_42_34.json").write_text(json.dumps(rec), encoding="utf-8")

    listed = client.get("/v1/explanations")
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) == 1
    assert items[0]["unit_id"] == 34 and items[0]["prompt_version"] == "explain_v4@eeccb2bc63ac"

    got = client.get("/v1/explanations/FD001/gru/42/34")
    assert got.status_code == 200
    body = got.json()
    assert body["explanation"]["llm"]["latency_s"] == pytest.approx(42.1)
    assert body["explanation"]["validator"]["attempts"] == 1
    assert body["explanation"]["retrieved"][0]["chunk_id"] == "sensor_reference-0001"
    assert body["explanation"]["queries"] == ["FD001 Critical s11"]


def test_get_saved_explanation_missing_404(isolated_exp_dir):
    r = client.get("/v1/explanations/FD001/lstm/42/1")
    assert r.status_code == 404


def test_chunks_endpoints():
    r = client.get("/v1/chunks", params={"q": "s11"})
    assert r.status_code == 200
    b = r.json()
    assert b["count"] >= 1
    cid = b["chunks"][0]["chunk_id"]

    one = client.get(f"/v1/chunks/{cid}")
    assert one.status_code == 200
    assert one.json()["chunk_id"] == cid

    missing = client.get("/v1/chunks/nonexistent_chunk_9999")
    assert missing.status_code == 404
