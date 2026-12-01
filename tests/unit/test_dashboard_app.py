"""Headless Streamlit AppTest suite covering all EngineIQ dashboard pages."""
from __future__ import annotations

from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
APP_PATH = ROOT / "src" / "engineiq" / "dashboard" / "app.py"

PAGE_SCRIPTS = [
    "app_pages/overview.py",
    "app_pages/accuracy.py",
    "app_pages/uncertainty.py",
    "app_pages/attribution.py",
    "app_pages/retrieval_kb.py",
    "app_pages/explanations.py",
    "app_pages/relevance.py",
    "app_pages/training_repro.py",
    "app_pages/export_print.py",
    "app_pages/printable_summary.py",
    "app_pages/verification.py",
]


def test_entrypoint_loads_overview():
    at = AppTest.from_file(APP_PATH, default_timeout=25).run()
    assert not at.exception
    assert len(at.title) >= 1


@pytest.mark.parametrize("page_rel", PAGE_SCRIPTS)
def test_page_renders_without_exception(page_rel: str):
    at = AppTest.from_file(APP_PATH, default_timeout=30).run()
    assert not at.exception
    at = at.switch_page(page_rel).run(timeout=30)
    assert not at.exception, f"{page_rel} raised: {at.exception}"


def test_explanations_live_unavailable_shows_honest_error(monkeypatch):
    class FakeResp:
        def __init__(self, code: int, payload: dict):
            self.status_code = code
            self._payload = payload
            self.headers = {"content-type": "application/json"}
            self.text = str(payload)

        def json(self):
            return self._payload

    def fake_get(url, **kwargs):
        if url.endswith("/v1/health"):
            return FakeResp(200, {"status": "ok"})
        if url.endswith("/v1/engines"):
            return FakeResp(200, {"dataset": "FD001", "unit_ids": [34]})
        return FakeResp(404, {"detail": "not found"})

    def fake_post(url, **kwargs):
        if url.endswith("/v1/predict"):
            return FakeResp(200, {
                "dataset": "FD001", "model": "lstm", "seed": 42, "unit_id": 34,
                "rul_pred": 10.2, "interval_level": 0.9, "rul_lo": 0.0, "rul_hi": 30.0,
                "health_state": "Critical",
                "top_sensors": [{"feature": "s11", "kind": "sensor", "delta_cycles": 4.2}],
                "official_true_rul": 7.0, "notes": [],
            })
        return FakeResp(503, {"detail": "LLM unreachable: connection refused"})

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(requests, "post", fake_post)

    at = AppTest.from_file(APP_PATH, default_timeout=30).run()
    at = at.switch_page("app_pages/explanations.py").run(timeout=30)
    at.checkbox(key="exp_live").check().run(timeout=30)
    at.button(key="exp_run_btn").click().run(timeout=30)
    assert not at.exception
    assert any("Explanation unavailable" in e.value for e in at.error)
