from fastapi.testclient import TestClient

from engineiq.service.app import app

client = TestClient(app)


def test_health():
    assert client.get("/v1/health").json() == {"status": "ok"}


def test_predict_gru_fd001():
    r = client.post("/v1/predict", json={"dataset": "FD001", "model": "gru", "unit_id": 34})
    assert r.status_code == 200
    b = r.json()
    assert 0 <= b["rul_pred"] <= 126
    assert b["rul_lo"] <= b["rul_pred"] <= b["rul_hi"]
    assert len(b["top_sensors"]) == 3


def test_unknown_engine():
    r = client.post("/v1/predict", json={"dataset": "FD001", "model": "gru", "unit_id": 9999})
    assert r.status_code == 404