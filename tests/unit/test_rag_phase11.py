"""Phase 11 (Axis 3) unit tests on toy data. No models, no network."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from engineiq.rag.axis3 import label_template, occlusion_rows, overlap, score_engine, summarise
from engineiq.rag.schema import Chunk


def _c(cid: str, comps, sens, doc_type="paper") -> Chunk:
    return Chunk(chunk_id=cid, doc_id=cid.rsplit("-", 1)[0], title="T", source_url="(t)", license="t",
                 doc_type=doc_type, text="text " + cid, n_tokens=2,
                 text_sha256=hashlib.sha256(("text " + cid).encode()).hexdigest(), component_tags=comps,
                 sensor_tags=sens, local_only=False)


def test_score_engine():
    chunks = [_c("a-0000", ["HPC"], ["s11"]), _c("b-0000", ["Fan"], []),
              _c("c-0000", [], ["s2"], "synthesized_note"), _c("d-0000", [], [])]
    s = score_engine(chunks, ["s11", "s4"], {"s11": "HPC", "s4": "LPT"})
    assert s == {"tag_precision": 0.25, "sensor_hit": 0.25, "share_authored": 0.25}


def test_occlusion_rows_top_k_and_order():
    def predict(X):  # prediction = 10 * mean of feature 0 - 5 * mean of feature 1
        return 10 * X[:, :, 0].mean(axis=1) - 5 * X[:, :, 1].mean(axis=1)

    X = np.ones((2, 30, 3))
    rows = occlusion_rows(predict, X, [7, 8], [50.0, 60.0], np.zeros(3), ["s2", "s3", "s4"], 2,
                          {"dataset": "FD001", "model": "toy", "seed": 42})
    assert len(rows) == 4 and rows[0]["unit"] == 7
    assert [r["feature"] for r in rows[:2]] == ["s2", "s3"]
    assert rows[0]["delta_cycles"] == -10.0 and rows[1]["delta_cycles"] == 5.0


def _per():
    rows = []
    for unit in range(6):
        rows.append({"dataset": "FD001", "model": "a", "unit": unit, "query": "q",
                     "retrieved": "x-0000 y-0000", "tag_precision": 1.0, "sensor_hit": 0.5,
                     "share_authored": 0.0})
        rows.append({"dataset": "FD001", "model": "b", "unit": unit, "query": "q",
                     "retrieved": "x-0000 z-0000", "tag_precision": 0.5, "sensor_hit": 0.5,
                     "share_authored": 1.0})
    return pd.DataFrame(rows)


def test_summarise_and_paired_differences():
    summ, paired = summarise(_per(), 200, 0)
    m = summ.set_index(["model", "metric"])["mean"]
    assert m[("a", "tag_precision")] == 1.0 and m[("b", "tag_precision")] == 0.5
    p = paired.set_index("metric")
    assert p.loc["tag_precision", "mean_diff"] == 0.5 and p.loc["tag_precision", "ci_excludes_zero"]
    assert not p.loc["sensor_hit", "ci_excludes_zero"]


def test_overlap_and_label_template():
    o = overlap(_per())
    assert o["jaccard"].iloc[0] == 1 / 3
    by_id = {c: _c(c, [], []) for c in ["x-0000", "y-0000", "z-0000"]}
    t = label_template(_per(), by_id, n_pairs=4)
    assert len(t) == 4 and set(t["model"]) == {"a", "b"} and (t["label_0_1_2"] == "").all()
    assert len(overlap(_per()[_per()["model"] == "a"])) == 0     # one model: no pairs, no crash


def test_relevance_label_summary():
    import pytest

    from engineiq.rag.eval_relevance import summarise_labels

    df = pd.DataFrame({"dataset": ["FD001"] * 4, "model": ["a", "a", "b", "b"],
                       "label_0_1_2": [2, 1, 0, ""]})
    s = summarise_labels(df, 100, 0).set_index(["dataset", "model", "metric"])["mean"]
    assert s[("FD001", "a", "mean_label")] == 1.5 and s[("FD001", "a", "share_sufficient")] == 0.5
    assert s[("all", "b", "share_useful")] == 0.0                 # the blank row is ignored
    with pytest.raises(ValueError):
        summarise_labels(df.assign(label_0_1_2=[3, 1, 0, 0]))
