"""Phase 9: turn one prediction into retrieval queries.

Input: the dataset, the predicted RUL (and health state), and the top sensors
from occlusion. Output: one main query plus one sub-query per top sensor; the
retriever fuses all of them with RRF.

Rules (CONTEXT.md section 8.6):
- Sensor phrases come from the EngineIQ sensor reference (symbol + description),
  parsed from ``authored/sensor_reference.md`` so there is one source of truth.
- No component tags are added to the queries. The tag-based relevance proxy of
  Phase 11 would otherwise be circular (limitation h). The descriptions in the
  sensor reference can still name a station ("HPC outlet"); that is the sensor's
  definition, not a tag.
- The fault context is dataset-level only (FD001: HPC degradation; FD003: HPC or
  fan degradation, from the dataset readme). It never names a fault for an engine.
- Operating settings (op1-op3) are not turned into queries: FD001 and FD003 have
  a single operating condition, so they carry no retrievable meaning.
- Deterministic: the same input always gives the same text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

DATASET_FAULTS = {  # cmapss_readme
    "FD001": "HPC degradation",
    "FD002": "HPC degradation",
    "FD003": "HPC degradation or fan degradation (the data do not say which engine has which)",
    "FD004": "HPC degradation or fan degradation (the data do not say which engine has which)",
}
_ROW = re.compile(r"^\|\s*(s\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")


@dataclass(frozen=True)
class SensorInfo:
    sensor_id: str
    symbol: str
    description: str

    @property
    def phrase(self) -> str:
        d = self.description
        if not d[:2].isupper():  # keep acronyms such as "LPT coolant bleed"
            d = d[0].lower() + d[1:]
        return f"{d} ({self.symbol})"


def load_sensor_info(path: str | Path) -> dict[str, SensorInfo]:
    """Parse the sensor table of sensor_reference.md: ID | Symbol | What it measures | ..."""
    out: dict[str, SensorInfo] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = _ROW.match(line)
        if m:
            out[m.group(1)] = SensorInfo(m.group(1), m.group(2), m.group(3))
    if len(out) != 21:
        raise ValueError(f"expected 21 sensors in {path}, found {len(out)}")
    return out


@dataclass(frozen=True)
class PredictionContext:
    dataset: str
    predicted_rul: float
    health_state: str
    top_sensors: list[tuple[str, float]] = field(default_factory=list)  # (feature, occlusion delta)


@dataclass(frozen=True)
class Queries:
    main: str
    sub: tuple[str, ...]

    @property
    def all(self) -> list[str]:
        return [self.main, *self.sub]


def build_queries(ctx: PredictionContext, sensors: dict[str, SensorInfo]) -> Queries:
    feats = [f for f, _ in ctx.top_sensors if f in sensors]
    unknown = [f for f, _ in ctx.top_sensors if f not in sensors and not f.startswith("op")]
    if unknown:
        raise ValueError(f"unknown sensor ids: {unknown}")
    parts = [(f"Simulated turbofan engine (C-MAPSS {ctx.dataset}) in {ctx.health_state} condition, "
             f"predicted remaining useful life {ctx.predicted_rul:.0f} cycles.")]
    if feats:
        parts.append("Largest contributing signals: "
                     + ", ".join(sensors[f].phrase for f in feats) + ".")
    if ctx.dataset in DATASET_FAULTS:
        parts.append(f"Fault context: {DATASET_FAULTS[ctx.dataset]}.")
    sub = tuple(f"How does the {sensors[f].phrase} change as a turbofan engine degrades "
                f"towards failure?" for f in feats)
    return Queries(" ".join(parts), sub)
