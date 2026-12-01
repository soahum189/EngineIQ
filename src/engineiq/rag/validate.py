"""Phase 10: validator for LLM explanations (CONTEXT.md section 8.7).

Rules (R1-R3 are from the brief; R4-R6 are the proposed additions; R7, the
simulated-data disclaimer, is appended by ``generate.py`` and never left to the LLM):

R1 the output parses as one JSON object and matches the schema.
R2 every cited chunk id exists in the knowledge base.
R3 every cited chunk id was retrieved for THIS request.
R4 every finding has at least one citation, and there is at least one finding,
   unless ``insufficient_evidence`` is true.
R5 numbers in the summary and claims match the prediction (predicted RUL,
   interval bounds, interval level, health thresholds, RUL cap) within 0.5, or
   occur in a retrieved passage; the summary names the payload's health state
   and no other; sensor ids/symbols named in the summary are top sensors.
R6 no manual-style reference (AMM, ATA chapter, FAA, EASA, airworthiness
   directive, service bulletin, task numbers) unless that exact string occurs in
   a retrieved passage.

Limit (limitation 6): the validator proves that sources exist and were
retrieved and that numbers are not invented; it does NOT prove the reasoning is
correct. That is what the human spot-check is for.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from engineiq.rag.query_builder import SensorInfo

HEALTH_STATES = ("Healthy", "Warning", "Critical")
FIXED_NUMBERS = (30.0, 100.0, 125.0)  # health thresholds and the RUL cap (configs/base.yaml)
_NUM = re.compile(r"(?<![A-Za-z0-9_.])-?\d+(?:\.\d+)?(?![A-Za-z0-9_])")
_MANUAL = re.compile(
    r"\bAMM\b|\bATA\s*(?:chapter\s*)?\d+|\bFAA\b|\bEASA\b|\bAD\s*\d{2,4}-\d+|"
    r"\bairworthiness directives?\b|\bservice bulletins?\b|\bSB\s*\d+|\btask\s*\d{2}-\d{2}",
    re.IGNORECASE)


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claim: str = Field(min_length=1)
    citations: list[str] = Field(default_factory=list)


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1)
    findings: list[Finding] = Field(default_factory=list, max_length=6)
    insufficient_evidence: bool = False
    caveats: list[str] = Field(default_factory=list, max_length=5)


@dataclass
class ValidationResult:
    passed: bool
    errors: list[str] = field(default_factory=list)
    explanation: Explanation | None = None


def _parse(text: str) -> dict:
    t = text.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", t, re.DOTALL)  # tolerate one code fence
    if fence:
        t = fence.group(1)
    obj = json.loads(t)
    if not isinstance(obj, dict):
        raise TypeError("top level is not an object")
    return obj


def allowed_numbers(payload: dict) -> list[float]:
    vals = [float(payload["rul_pred"]), *FIXED_NUMBERS]
    for k in ("rul_lo", "rul_hi"):
        if payload.get(k) is not None:
            vals.append(float(payload[k]))
    if payload.get("interval_level") is not None:
        lvl = float(payload["interval_level"])
        vals += [lvl, 100 * lvl]
    vals += [abs(float(s["delta_cycles"])) for s in payload.get("top_sensors", [])]
    return vals


def validate(text: str, payload: dict, retrieved: dict[str, str], known_ids: set[str],
             sensors: dict[str, SensorInfo]) -> ValidationResult:
    """retrieved: chunk_id -> text of every chunk retrieved for this request."""
    try:
        exp = Explanation(**_parse(text))
    except (json.JSONDecodeError, ValueError, ValidationError, TypeError) as e:
        return ValidationResult(False, [f"R1 output is not valid explanation JSON: {str(e)[:200]}"])
    errors: list[str] = []
    cited = [c for f in exp.findings for c in f.citations]
    for c in dict.fromkeys(cited):
        if c not in known_ids:
            errors.append(f"R2 cited chunk does not exist: {c}")
        elif c not in retrieved:
            errors.append(f"R3 cited chunk was not retrieved for this request: {c}")
    if not exp.insufficient_evidence:
        if not exp.findings:
            errors.append("R4 no findings although insufficient_evidence is false")
        errors += [f"R4 finding {i} has no citation" for i, f in enumerate(exp.findings, 1)
                   if not f.citations]

    evidence = " ".join(retrieved.values())
    evidence_nums = {float(m) for m in _NUM.findall(evidence)}
    ok_vals = allowed_numbers(payload)
    for where, txt in [("summary", exp.summary)] + [(f"finding {i}", f.claim)
                                                   for i, f in enumerate(exp.findings, 1)]:
        for m in _NUM.findall(txt):
            v = float(m)
            if not any(abs(v - a) <= 0.5 for a in ok_vals) and v not in evidence_nums:
                errors.append(f"R5 number {m} in {where} matches neither the prediction nor the evidence")
    state = payload["health_state"]
    named = [s for s in HEALTH_STATES if re.search(rf"\b{s}\b", exp.summary, re.IGNORECASE)]
    if state not in named:
        errors.append(f"R5 summary does not state the health state {state}")
    errors += [f"R5 summary names health state {s}, prediction is {state}" for s in named if s != state]
    top = {s["feature"] for s in payload.get("top_sensors", [])}
    for sid, info in sensors.items():
        if sid in top:
            continue
        if re.search(rf"(?<![A-Za-z0-9_]){re.escape(info.symbol)}(?![A-Za-z0-9_])", exp.summary) or \
           re.search(rf"\b{sid}\b", exp.summary):
            errors.append(f"R5 summary names sensor {info.symbol} ({sid}), which is not a top sensor")

    everything = " ".join([exp.summary, *(f.claim for f in exp.findings), *exp.caveats])
    for m in {m.group(0) for m in _MANUAL.finditer(everything)}:
        if m.lower() not in evidence.lower():
            errors.append(f"R6 manual-style reference not found in the evidence: {m!r}")
    return ValidationResult(not errors, errors, exp)
