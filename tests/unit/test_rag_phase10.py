"""Phase 10 unit tests: prompt, LLM clients, validator, generation. No network."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import httpx
import pytest

from engineiq.rag.generate import DISCLAIMER, explain, save
from engineiq.rag.llm import (
    LLMError,
    LLMResult,
    OllamaClient,
    OpenAICompatibleClient,
    ReplayClient,
    make_client,
)
from engineiq.rag.prompts import load_prompt, render_user
from engineiq.rag.query_builder import load_sensor_info
from engineiq.rag.retrieve import Retriever
from engineiq.rag.schema import Chunk
from engineiq.rag.validate import validate

ROOT = Path(__file__).resolve().parents[2]
SENSORS = load_sensor_info(ROOT / "data/knowledge_base/authored/sensor_reference.md")
PROMPT = load_prompt(ROOT / "prompts/explain_v1.txt")

PAYLOAD = {"dataset": "FD003", "model": "gru", "seed": 42, "unit_id": 54, "rul_pred": 18.43,
           "interval_level": 0.9, "rul_lo": 6.2, "rul_hi": 33.9, "health_state": "Critical",
           "top_sensors": [{"feature": "s11", "kind": "sensor", "delta_cycles": 6.4},
                           {"feature": "s7", "kind": "sensor", "delta_cycles": -3.1}],
           "official_true_rul": 21.0}


def _chunk(i: int, text: str) -> Chunk:
    return Chunk(chunk_id=f"toy-{i:04d}", doc_id="toy", title="Toy source", source_url="(test)",
                 license="test", page=3, section=None, doc_type="paper", text=text,
                 n_tokens=len(text.split()), text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                 local_only=False)


CHUNKS = [
    _chunk(0, "Static pressure at the HPC outlet Ps30 rises as the engine approaches failure in FD001."),
    _chunk(1, "In FD003 44 engines show rising P30 total pressure at the HPC outlet."),
    _chunk(2, "The stall margin limit was set at 15% for the HPC. See AMM 72-00 for nothing."),
    _chunk(3, "Unrelated text about the weather in the Alps."),
]
RETRIEVED = {c.chunk_id: c.text for c in CHUNKS[:3]}
KNOWN = {c.chunk_id for c in CHUNKS} | {"other-0001"}


def good(**over) -> str:
    obj = {"summary": "The engine is in Critical condition with a predicted RUL of 18.4 cycles "
                      "(90% interval 6.2 to 33.9).",
           "findings": [{"claim": "Ps30 rises as engines approach failure.", "citations": ["toy-0000"]}],
           "insufficient_evidence": False,
           "caveats": ["Occlusion shows what the model relied on, not a physical cause."]}
    obj.update(over)
    return json.dumps(obj)


# ---------------------------------------------------------------- prompt
def test_prompt_version_and_render():
    assert PROMPT.version.startswith("explain_v1@") and len(PROMPT.version) == len("explain_v1@") + 12
    user = render_user(PROMPT, PAYLOAD, CHUNKS[:2], SENSORS)
    assert "chunk_id: toy-0000" in user and "chunk_id: toy-0001" in user
    assert "18.4 cycles" in user and "90% interval: 6.2 to 33.9" in user and "(Ps30)" in user
    assert "21.0" not in user and "official" not in user          # true RUL never reaches the LLM
    assert "$" not in user                                       # every placeholder filled
    no_iv = render_user(PROMPT, {**PAYLOAD, "rul_lo": None, "rul_hi": None}, CHUNKS[:1], SENSORS)
    assert "Interval: not available" in no_iv


def test_prompt_needs_both_sections(tmp_path: Path):
    p = tmp_path / "bad.txt"
    p.write_text("### SYSTEM\nonly system")
    with pytest.raises(ValueError):
        load_prompt(p)


# ---------------------------------------------------------------- clients
def test_replay_client_and_missing_key():
    c = ReplayClient()
    c.add("sys", "usr", "hello")
    assert c.generate("sys", "usr", 10, 0.0).text == "hello"
    with pytest.raises(LLMError):
        c.generate("sys", "other", 10, 0.0)


def test_ollama_client_with_mock_transport():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen.update(json.loads(req.content), path=req.url.path)
        return httpx.Response(200, json={"model": "m1", "message": {"content": "{}"},
                                         "prompt_eval_count": 5, "eval_count": 2})

    c = OllamaClient("http://x:11434", "m1", transport=httpx.MockTransport(handler))
    r = c.generate("S", "U", 50, 0.0)
    assert r.text == "{}" and r.provider == "ollama" and r.completion_tokens == 2
    assert seen["path"] == "/api/chat" and seen["format"] == "json" and seen["options"]["temperature"] == 0.0


def test_openai_compatible_client_key_and_errors(monkeypatch):
    monkeypatch.setenv("TEST_KEY", "secret")
    seen = {}

    def ok(req: httpx.Request) -> httpx.Response:
        seen["auth"] = req.headers.get("authorization")
        return httpx.Response(200, json={"choices": [{"message": {"content": "{\"a\":1}"}}],
                                         "usage": {"prompt_tokens": 3, "completion_tokens": 1}})

    c = OpenAICompatibleClient("http://h/v1", "m", "TEST_KEY", transport=httpx.MockTransport(ok))
    assert c.generate("S", "U", 10, 0.0).prompt_tokens == 3 and seen["auth"] == "Bearer secret"
    bad = OpenAICompatibleClient("http://h/v1", "m", "TEST_KEY",
                                 transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(LLMError):
        bad.generate("S", "U", 10, 0.0)


def test_make_client_requires_a_model():
    assert make_client({"provider": "replay"}).provider == "replay"
    with pytest.raises(ValueError):
        make_client({"provider": "ollama", "model": "TBD"})


# ---------------------------------------------------------------- validator
def test_valid_explanation_passes():
    r = validate(good(), PAYLOAD, RETRIEVED, KNOWN, SENSORS)
    assert r.passed, r.errors
    fenced = validate("```json\n" + good() + "\n```", PAYLOAD, RETRIEVED, KNOWN, SENSORS)
    assert fenced.passed


@pytest.mark.parametrize(("text", "code"), [
    ("not json", "R1"),
    (json.dumps({"summary": "x", "extra": 1}), "R1"),
    (good(findings=[{"claim": "c", "citations": ["nope-0000"]}]), "R2"),
    (good(findings=[{"claim": "c", "citations": ["toy-0003"]}]), "R3"),
    (good(findings=[{"claim": "c", "citations": []}]), "R4"),
    (good(findings=[]), "R4"),
    (good(summary="Critical condition, predicted RUL of 57 cycles."), "R5"),
    (good(summary="The engine is in Warning condition at 18.4 cycles."), "R5"),
    (good(summary="Critical at 18.4 cycles, driven by T50."), "R5"),
    (good(caveats=["Follow the FAA guidance."]), "R6"),
])
def test_validator_rules(text: str, code: str):
    r = validate(text, PAYLOAD, RETRIEVED, KNOWN, SENSORS)
    assert not r.passed and any(e.startswith(code) for e in r.errors), r.errors


def test_numbers_and_references_from_evidence_are_allowed():
    text = good(findings=[{"claim": "44 engines show rising P30, and the HPC stall margin limit was 15%.",
                           "citations": ["toy-0001", "toy-0002"]},
                          {"claim": "The source mentions AMM 72-00.", "citations": ["toy-0002"]}])
    r = validate(text, PAYLOAD, RETRIEVED, KNOWN, SENSORS)
    assert r.passed, r.errors


def test_insufficient_evidence_may_have_no_findings():
    r = validate(good(findings=[], insufficient_evidence=True), PAYLOAD, RETRIEVED, KNOWN, SENSORS)
    assert r.passed, r.errors


# ---------------------------------------------------------------- generation
class Scripted:
    provider, model = "scripted", "s1"

    def __init__(self, texts):
        self.texts, self.messages = list(texts), []

    def generate(self, system, user, max_tokens, temperature):
        self.messages.append(user)
        t = self.texts.pop(0)
        if isinstance(t, Exception):
            raise t
        return LLMResult(t, self.model, self.provider, 0.01)


def _retriever() -> Retriever:
    return Retriever(CHUNKS)


def _cite_retrieved(client_texts_fn):
    """Build an answer that cites the first chunk the toy retriever actually returns."""
    r = _retriever()
    from engineiq.rag.query_builder import PredictionContext, build_queries

    ctx = PredictionContext("FD003", 18.43, "Critical", [("s11", 6.4), ("s7", -3.1)])
    first = r.retrieve(build_queries(ctx, SENSORS).all, 5, "bm25")[0].chunk_id
    return r, client_texts_fn(first)


def test_explain_ok_first_attempt(tmp_path: Path):
    r, texts = _cite_retrieved(lambda cid: [good(findings=[{"claim": "Ps30 rises near failure.",
                                                           "citations": [cid]}])])
    rec = explain(PAYLOAD, r, Scripted(texts), PROMPT, SENSORS, mode="bm25")
    assert rec["status"] == "ok" and rec["validator"] == {"passed": True, "errors": [], "attempts": 1}
    assert rec["disclaimer"] == DISCLAIMER and rec["citations"][0]["title"] == "Toy source"
    assert rec["llm"]["prompt_version"] == PROMPT.version and "official_true_rul" not in rec
    p = save(tmp_path, rec)
    assert p.name == "FD003_gru_42_54.json" and json.loads(p.read_text())["status"] == "ok"


def test_explain_retries_once_with_errors(tmp_path: Path):
    r, texts = _cite_retrieved(lambda cid: [
        good(findings=[{"claim": "c", "citations": ["toy-9999"]}]),
        good(findings=[{"claim": "Ps30 rises near failure.", "citations": [cid]}])])
    client = Scripted(texts)
    rec = explain(PAYLOAD, r, client, PROMPT, SENSORS, mode="bm25")
    assert rec["status"] == "ok" and rec["validator"]["attempts"] == 2
    assert "failed these checks" in client.messages[1] and "toy-9999" in client.messages[1]


def test_explain_unavailable_after_two_failures_is_logged(tmp_path: Path):
    log = tmp_path / "failures.jsonl"
    rec = explain(PAYLOAD, _retriever(), Scripted(["bad", "still bad"]), PROMPT, SENSORS,
                  mode="bm25", failure_log=log)
    assert rec["status"] == "unavailable" and rec["summary"] is None and rec["findings"] == []
    assert rec["validator"]["attempts"] == 2 and rec["disclaimer"] == DISCLAIMER
    assert json.loads(log.read_text().splitlines()[0])["unit_id"] == 54


def test_explain_llm_error_and_insufficient_evidence():
    rec = explain(PAYLOAD, _retriever(), Scripted([LLMError("down")]), PROMPT, SENSORS, mode="bm25")
    assert rec["status"] == "unavailable" and rec["validator"]["errors"][0].startswith("LLM error")
    ins = explain(PAYLOAD, _retriever(), Scripted([good(findings=[], insufficient_evidence=True)]),
                  PROMPT, SENSORS, mode="bm25")
    assert ins["status"] == "insufficient_evidence" and ins["citations"] == []


def test_phase10_summary(tmp_path: Path):
    from engineiq.rag.phase10_summary import collect, summarise

    r, texts = _cite_retrieved(lambda cid: [good(findings=[{"claim": "Ps30 rises.", "citations": [cid]}])])
    save(tmp_path, explain(PAYLOAD, r, Scripted(texts), PROMPT, SENSORS, mode="bm25"))
    df = collect(tmp_path / "phase10" / "explanations")
    s = summarise(df, n_failures=1)
    assert len(df) == 1 and s["status_ok"] == 1 and s["attempted"] == 2 and s["pass_rate"] == 0.5
    assert s["first_attempt_pass"] == 1 and "scripted / s1 / explain_v1@" in s["llm"][0]
