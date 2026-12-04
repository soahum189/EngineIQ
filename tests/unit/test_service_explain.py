"""Phase 14: /v1/explain (cache first, 404, 503). Needs the trained models (runs on the Mac/Windows)."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

import engineiq.service.app as svc

client = TestClient(svc.app)
REQ = {"dataset": "FD001", "model": "gru", "unit_id": 34}


def _cached(pred: dict, **over) -> dict:
    rec = {"dataset": "FD001", "model": "gru", "seed": 42, "unit_id": 34, "rul_pred": pred["rul_pred"],
           "status": "ok", "summary": "Critical, predicted RUL as given.",
           "findings": [{"claim": "Ps30 rises near failure.", "citations": ["sensor_reference-0001"]}],
           "caveats": ["Simulated data."],
           "citations": [{"chunk_id": "sensor_reference-0001", "doc_id": "sensor_reference",
                          "title": "EngineIQ sensor reference", "page": None, "license": "project-authored",
                          "source_url": "(project-authored)"}],
           "validator": {"passed": True, "errors": [], "attempts": 1},
           "llm": {"provider": "replay", "model": "test", "prompt_version": "explain_v1@abc",
                   "generated_at": "2026-11-10T00:00:00+00:00"},
           "disclaimer": "Research prototype."}
    rec.update(over)
    return rec


@pytest.fixture()
def cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(svc, "_explanation_dir", lambda: tmp_path)
    monkeypatch.setattr(svc, "_llm_configured", lambda: False)
    return tmp_path


def test_explain_served_from_cache(cache_dir):
    pred = client.post("/v1/predict", json=REQ).json()
    (cache_dir / "FD001_gru_42_34.json").write_text(json.dumps(_cached(pred)))
    r = client.post("/v1/explain", json=REQ)
    assert r.status_code == 200
    b = r.json()
    assert b["rul_pred"] == pred["rul_pred"] and b["explanation"]["status"] == "ok"
    assert b["explanation"]["llm"]["from_cache"] is True and b["disclaimer"]
    assert b["explanation"]["citations"][0]["doc_id"] == "sensor_reference"


def test_explain_503_without_cache_or_llm(cache_dir):
    r = client.post("/v1/explain", json=REQ)
    assert r.status_code == 503 and "/v1/predict still works" in r.json()["detail"]


def test_explain_ignores_stale_or_failed_cache(cache_dir):
    pred = client.post("/v1/predict", json=REQ).json()
    path = cache_dir / "FD001_gru_42_34.json"
    path.write_text(json.dumps(_cached(pred, rul_pred=pred["rul_pred"] + 5)))
    assert client.post("/v1/explain", json=REQ).status_code == 503
    path.write_text(json.dumps(_cached(pred, status="unavailable")))
    assert client.post("/v1/explain", json=REQ).status_code == 503
    path.write_text(json.dumps(_cached(pred)))
    assert client.post("/v1/explain", json={**REQ, "use_cache": False}).status_code == 503


def test_explain_unknown_engine_404(cache_dir):
    assert client.post("/v1/explain", json={**REQ, "unit_id": 9999}).status_code == 404


def test_explain_env_override_and_bm25_online_fallback(tmp_path, monkeypatch):
    from engineiq.rag.llm import LLMResult
    from engineiq.rag.prompts import load_prompt
    from engineiq.rag.query_builder import load_sensor_info
    from engineiq.rag.retrieve import load_retriever

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    cfg = svc._effective_llm_cfg()
    assert cfg["provider"] == "openai_compatible"
    assert cfg["api_key_env"] == "GEMINI_API_KEY"
    assert svc._llm_configured() is True

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
    assert svc._llm_configured() is False

    class FakeClient:
        provider = "openai_compatible"
        model = "gemini-2.5-flash"

        def generate(self, system: str, user: str, max_tokens: int, temperature: float) -> LLMResult:
            payload = {
                "summary": "Critical condition, predicted RUL 7.2 cycles (90% interval 0.0 to 26.4).",
                "findings": [{"claim": "Engine state is Critical.", "citations": ["sensor_reference-0001"]}],
                "insufficient_evidence": False,
                "caveats": ["Simulated C-MAPSS data."],
            }
            return LLMResult(json.dumps(payload), self.model, self.provider, 0.05)

    monkeypatch.setattr(svc, "_llm_configured", lambda: True)
    monkeypatch.setattr(svc, "_explanation_dir", lambda: tmp_path)
    monkeypatch.setattr(
        svc,
        "_rag_parts",
        lambda: (
            load_retriever(svc._cfg().rag, None, include_local=False),
            FakeClient(),
            load_prompt("prompts/explain_v4.txt"),
            load_sensor_info("data/knowledge_base/authored/sensor_reference.md"),
        ),
    )
    monkeypatch.setattr(
        "engineiq.rag.generate.save",
        lambda results_dir, rec: tmp_path / "saved.json",
    )
    r = client.post("/v1/explain", json={**REQ, "use_cache": False})
    assert r.status_code == 200
    body = r.json()
    assert body["explanation"]["llm"]["from_cache"] is False
    assert body["explanation"]["validator"]["passed"] is True
