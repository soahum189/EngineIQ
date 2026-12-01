"""Phase 8: validated records of the knowledge base (sources and chunks)."""
from __future__ import annotations

import hashlib
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DocType = Literal[
    "paper", "nasa_report", "educational", "dataset_readme",
    "sensor_reference", "synthesized_note", "project_note",
]
COMPONENTS = ("Fan", "LPC", "HPC", "Core", "LPT", "Combustor", "Engine_level", "Cooling")
FAULT_MODES = ("HPC_degradation", "fan_degradation")
SENSORS = tuple(f"s{i}" for i in range(1, 22))
DOC_ID_RE = re.compile(r"^[a-z0-9_]+$")
CHUNK_ID_RE = re.compile(r"^[a-z0-9_]+-\d{4}$")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Source(BaseModel):
    """One row of data/knowledge_base/SOURCES.md."""

    model_config = ConfigDict(extra="forbid")

    doc_id: str
    title: str = Field(min_length=1)
    authors: str = Field(min_length=1)
    url: str = Field(min_length=1)
    license: str = Field(min_length=1)
    date_retrieved: str = Field(min_length=1)
    local_path: str = Field(min_length=1)
    doc_type: DocType
    redistribute: bool
    included: bool
    notes: str = ""

    @field_validator("doc_id")
    @classmethod
    def _doc_id(cls, v: str) -> str:
        if not DOC_ID_RE.match(v):
            raise ValueError(f"doc_id must be lowercase letters, digits or _: {v!r}")
        return v


class Chunk(BaseModel):
    """One retrievable passage. Field names follow the brief, plus four proposed extras
    (text, n_tokens, text_sha256, tag_review_status) and local_only (option B sources)."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    doc_id: str
    title: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    license: str = Field(min_length=1)
    page: int | None = None
    section: str | None = None
    doc_type: DocType
    text: str = Field(min_length=1)
    n_tokens: int = Field(gt=0)
    text_sha256: str
    component_tags: list[str] = Field(default_factory=list)
    sensor_tags: list[str] = Field(default_factory=list)
    fault_mode_tags: list[str] = Field(default_factory=list)
    tag_review_status: Literal["auto", "reviewed"] = "auto"
    local_only: bool

    @model_validator(mode="after")
    def _consistent(self) -> Chunk:
        if not DOC_ID_RE.match(self.doc_id):
            raise ValueError(f"bad doc_id {self.doc_id!r}")
        if not CHUNK_ID_RE.match(self.chunk_id) or self.chunk_id.rsplit("-", 1)[0] != self.doc_id:
            raise ValueError(f"chunk_id {self.chunk_id!r} must be '<doc_id>-NNNN'")
        if self.text_sha256 != sha256_text(self.text):
            raise ValueError(f"text_sha256 does not match the text of {self.chunk_id}")
        for tag in self.component_tags:
            if tag not in COMPONENTS:
                raise ValueError(f"unknown component tag {tag!r}")
        for tag in self.sensor_tags:
            if tag not in SENSORS:
                raise ValueError(f"unknown sensor tag {tag!r}")
        for tag in self.fault_mode_tags:
            if tag not in FAULT_MODES:
                raise ValueError(f"unknown fault-mode tag {tag!r}")
        return self
