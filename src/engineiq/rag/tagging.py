"""Phase 8: rule-based chunk tags (rules documented in docs/KB_TAGGING_RULES.md).

Tags are 'auto' until a person reviews them. They never state per-engine ground truth.
"""
from __future__ import annotations

import re

# Sensor symbols from Saxena et al. (2008), Table 2. Longest symbols first so that
# 'Nf_dmd' is not also read as 'Nf'.
SYMBOLS = {
    "PCNfR_dmd": "s19", "Nf_dmd": "s18", "htBleed": "s17", "farB": "s16", "Ps30": "s11",
    "T24": "s2", "T30": "s3", "T50": "s4", "P15": "s6", "P30": "s7", "NRf": "s13", "NRc": "s14",
    "BPR": "s15", "W31": "s20", "W32": "s21", "epr": "s10", "phi": "s12", "Nf": "s8", "Nc": "s9",
    "T2": "s1", "P2": "s5",
}
_SYMBOL_RE = re.compile(
    r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, SYMBOLS), key=len, reverse=True))
    + r")(?![A-Za-z0-9_])"
)
_SENSOR_ID_RE = re.compile(r"(?<![A-Za-z0-9_])s(1[0-9]|2[01]|[1-9])(?![A-Za-z0-9_])")

COMPONENT_RULES = {
    "Fan": r"\bfan\b",
    "LPC": r"\bLPC\b|\blow[- ]pressure compressor\b",
    "HPC": r"\bHPC\b|\bhigh[- ]pressure compressor\b",
    "Core": r"\bcore\b",
    "LPT": r"\bLPT\b|\blow[- ]pressure turbine\b",
    "Combustor": r"\bcombustor\b|\bburner\b",
    "Engine_level": r"\bengine pressure ratio\b",
    "Cooling": r"\bcoolant\b|\bcooling\b",
}
FAULT_RULES = {
    "HPC_degradation": r"\b(HPC|high[- ]pressure compressor)\s+(degradation|deterioration|fault)",
    "fan_degradation": r"\bfan\s+(degradation|deterioration|fault)",
}
_COMP = {k: re.compile(v, re.IGNORECASE) for k, v in COMPONENT_RULES.items()}
_FAULT = {k: re.compile(v, re.IGNORECASE) for k, v in FAULT_RULES.items()}


def sensor_tags(text: str) -> list[str]:
    found = {SYMBOLS[m.group(1)] for m in _SYMBOL_RE.finditer(text)}
    found |= {f"s{m.group(1)}" for m in _SENSOR_ID_RE.finditer(text)}
    return sorted(found, key=lambda s: int(s[1:]))


def component_tags(text: str) -> list[str]:
    return [name for name, rx in _COMP.items() if rx.search(text)]


def fault_mode_tags(text: str) -> list[str]:
    return [name for name, rx in _FAULT.items() if rx.search(text)]
