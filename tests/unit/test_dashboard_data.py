"""Unit tests for dashboard data access using small temporary fixtures."""
from __future__ import annotations

import json
import zipfile
from io import BytesIO

import pandas as pd
import pytest

from engineiq.dashboard import data_access as da


def test_read_text_utf8_fallback_handles_cp1252_and_missing(tmp_path):
    missing = da.read_text_utf8_fallback(tmp_path / "nope.md")
    assert not missing.ok
    assert "file not found:" in missing.error

    cp = tmp_path / "cp1252.md"
    cp.write_bytes("14.90 \xb1 0.31 cycles".encode("latin1"))
    res = da.read_text_utf8_fallback(cp)
    assert res.ok
    assert "14.90 ± 0.31 cycles" == res.data


def test_read_csv_and_json_missing(tmp_path):
    c = da.read_csv_safe(tmp_path / "missing.csv")
    assert not c.ok and "file not found:" in c.error

    j = da.read_json_safe(tmp_path / "missing.json")
    assert not j.ok and "file not found:" in j.error


def test_save_spot_check_validates_and_writes_utf8(tmp_path):
    p = tmp_path / "spot_check.csv"
    df = pd.DataFrame([
        {"file": "a.json", "reasoning_acceptable": "YES", "notes": "looks good — ok"},
        {"file": "b.json", "reasoning_acceptable": "", "notes": None},
    ])
    da.save_spot_check(df, p)
    loaded = pd.read_csv(p, encoding="utf-8", keep_default_na=False)
    assert loaded.loc[0, "reasoning_acceptable"] == "yes"
    assert loaded.loc[1, "reasoning_acceptable"] == ""
    assert "looks good — ok" == loaded.loc[0, "notes"]

    bad = pd.DataFrame([{"file": "a.json", "reasoning_acceptable": "maybe", "notes": ""}])
    with pytest.raises(ValueError, match="reasoning_acceptable"):
        da.save_spot_check(bad, p)

    with pytest.raises(ValueError, match="Refusing"):
        da.save_spot_check(df, tmp_path / "other.csv")


def test_save_relevance_labels_creates_one_time_backup(tmp_path):
    p = tmp_path / "relevance_labels.csv"
    orig = pd.DataFrame([{"dataset": "FD001", "model": "gru", "unit": 1, "label_0_1_2": 1, "notes": "init"}])
    orig.to_csv(p, index=False, encoding="utf-8")

    edited1 = orig.copy()
    edited1.loc[0, "label_0_1_2"] = 2
    out1, backup1 = da.save_relevance_labels(edited1, p)
    assert out1 == p
    assert backup1 == tmp_path / "relevance_labels_before_edit.csv"
    assert pd.read_csv(backup1).loc[0, "label_0_1_2"] == 1

    # Second write must keep original backup untouched
    edited2 = orig.copy()
    edited2.loc[0, "label_0_1_2"] = 0
    _, backup2 = da.save_relevance_labels(edited2, p)
    assert backup2 is None
    assert pd.read_csv(backup1).loc[0, "label_0_1_2"] == 1
    assert pd.read_csv(p).loc[0, "label_0_1_2"] == 0

    bad = orig.copy()
    bad.loc[0, "label_0_1_2"] = 5
    with pytest.raises(ValueError, match="0, 1, or 2"):
        da.save_relevance_labels(bad, p)


def test_build_results_zip_and_verify_files(tmp_path):
    (tmp_path / "results" / "phase5").mkdir(parents=True)
    (tmp_path / "results" / "phase5" / "accuracy_table.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (tmp_path / "results" / "phase5" / "fig.png").write_bytes(b"PNGDATA")
    (tmp_path / "RESULTS.md").write_text("# Results", encoding="utf-8")

    raw_zip = da.build_results_zip(tmp_path)
    with zipfile.ZipFile(BytesIO(raw_zip), "r") as zf:
        names = set(zf.namelist())
    assert "results/phase5/accuracy_table.csv" in names
    assert "results/phase5/fig.png" in names
    assert "RESULTS.md" in names

    checks = da.verify_all_ui_files(tmp_path)
    acc = next(r for r in checks if r["rel_path"] == "results/phase5/accuracy_table.csv")
    assert acc["exists"] is True and acc["size_bytes"] > 0
    miss = next(r for r in checks if r["rel_path"] == "LIMITATIONS.md")
    assert miss["exists"] is False and miss["mtime_utc"] == "missing"


def test_list_saved_explanations_from_fixture(tmp_path):
    exp_dir = tmp_path / "results" / "phase10" / "explanations"
    exp_dir.mkdir(parents=True)
    rec = {
        "dataset": "FD001", "model": "gru", "seed": 42, "unit_id": 10,
        "status": "ok", "rul_pred": 55.2,
        "validator": {"passed": True, "attempts": 1},
        "llm": {"prompt_version": "explain_v4@eeccb2bc63ac"},
    }
    (exp_dir / "FD001_gru_42_10.json").write_text(json.dumps(rec), encoding="utf-8")
    items = da.list_saved_explanations(tmp_path)
    assert len(items) == 1
    assert items[0]["unit_id"] == 10 and items[0]["validator_passed"] is True
