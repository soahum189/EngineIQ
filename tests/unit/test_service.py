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


def test_cloud_fallback_without_models_or_raw(monkeypatch):
    import engineiq.service.app as svc

    monkeypatch.setattr(svc, "_live_model_available", lambda ds, model, seed: False)
    r = client.post("/v1/predict", json={"dataset": "FD001", "model": "gru", "unit_id": 34, "seed": 42})
    assert r.status_code == 200
    b = r.json()
    assert b["rul_lo"] <= b["rul_pred"] <= b["rul_hi"]
    assert len(b["top_sensors"]) == 3

    r_other = client.post("/v1/predict", json={"dataset": "FD001", "model": "lstm", "unit_id": 12, "seed": 42})
    assert r_other.status_code == 200
    assert r_other.json()["top_sensors"] == []
    assert any("Precomputed cloud mode" in n for n in r_other.json()["notes"])

    r_miss = client.post("/v1/predict", json={"dataset": "FD001", "model": "gru", "unit_id": 9999})
    assert r_miss.status_code == 404
    assert client.get("/", follow_redirects=False).status_code in (302, 307)


def test_runs_snapshot_fallback_when_models_store_absent(tmp_path, monkeypatch):
    import shutil

    import engineiq.service.results_store as store

    (tmp_path / "results" / "phase3").mkdir(parents=True)
    (tmp_path / "src" / "engineiq" / "service").mkdir(parents=True)
    for ds in ("FD001", "FD003"):
        shutil.copy2(store.REPO_ROOT / "results" / "phase3" / f"split_manifest_{ds}.json", tmp_path / "results" / "phase3" / f"split_manifest_{ds}.json")
    shutil.copy2(store.REPO_ROOT / "src" / "engineiq" / "service" / "runs_metadata_snapshot.json", tmp_path / "src" / "engineiq" / "service" / "runs_metadata_snapshot.json")

    monkeypatch.setattr(store, "_repo_root", lambda: tmp_path)
    runs_resp = store.get_runs()
    assert len(runs_resp.runs) == 40
    assert "(snapshot)" in runs_resp.source_file
    lgb_curve = store.get_training_curve("FD001", "lightgbm", 42)
    assert lgb_curve.has_epochs is False
    assert "(snapshot)" in lgb_curve.source_file