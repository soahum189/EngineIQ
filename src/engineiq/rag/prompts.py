"""Phase 10: versioned prompt files and rendering.

A prompt file has two sections, ``### SYSTEM`` and ``### USER``; the user part is
a ``string.Template`` ($name placeholders, so the JSON braces in the text need no
escaping). The prompt version is the file stem plus the first 12 hex digits of
the file's sha256, so any edit to the wording gives a new version id that is
saved with every explanation.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from string import Template

from engineiq.rag.query_builder import SensorInfo
from engineiq.rag.schema import Chunk


@dataclass(frozen=True)
class Prompt:
    name: str
    sha256: str
    system: str
    user_template: Template

    @property
    def version(self) -> str:
        return f"{self.name}@{self.sha256[:12]}"


def load_prompt(path: str | Path) -> Prompt:
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    if "### SYSTEM" not in raw or "### USER" not in raw:
        raise ValueError(f"{p}: needs '### SYSTEM' and '### USER' sections")
    system, user = raw.split("### USER", 1)
    system = system.split("### SYSTEM", 1)[1].strip()
    return Prompt(p.stem, hashlib.sha256(raw.encode()).hexdigest(), system, Template(user.strip()))


def _fmt(x: float) -> str:
    return f"{x:.1f}"


def render_user(prompt: Prompt, payload: dict, evidence: list[Chunk],
                sensors: dict[str, SensorInfo]) -> str:
    """payload: the /v1/predict response fields. The true RUL is never put in the prompt."""
    lines = []
    for s in payload.get("top_sensors", []):
        f, d = s["feature"], float(s["delta_cycles"])
        name = sensors[f].phrase if f in sensors else f
        lines.append(f"  - {f}: {name}, delta {d:+.1f}")
    if payload.get("rul_lo") is not None and payload.get("rul_hi") is not None:
        level = round(100 * float(payload.get("interval_level", 0.9)))
        interval = (f"{level}% interval: {_fmt(payload['rul_lo'])} to {_fmt(payload['rul_hi'])} cycles "
                    "(calibrated on validation engines)")
    else:
        interval = "Interval: not available"
    ev = "\n\n".join(f"[{i}] chunk_id: {c.chunk_id} | source: {c.title}"
                     f"{f', page {c.page}' if c.page else ''}\n{c.text}"
                     for i, c in enumerate(evidence, start=1))
    return prompt.user_template.substitute(
        dataset=payload["dataset"], model=payload.get("model", "unknown"),
        unit_id=payload.get("unit_id", "unknown"), rul_pred=_fmt(payload["rul_pred"]),
        interval_line=interval, health_state=payload["health_state"],
        sensor_lines="\n".join(lines) or "  - (none)", evidence=ev)
