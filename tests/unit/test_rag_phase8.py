"""Phase 8: knowledge-base schema, loading, chunking, tagging and build (no network)."""
import hashlib
import itertools
import json

import pytest
from pydantic import ValidationError

from engineiq.rag.build_kb import build
from engineiq.rag.chunking import approx_tokens, chunk_blocks
from engineiq.rag.ingest import Block, clean_text, load_markdown
from engineiq.rag.schema import Chunk, sha256_text
from engineiq.rag.sources import read_sources
from engineiq.rag.tagging import component_tags, fault_mode_tags, sensor_tags

CFG = {"min": 300, "max": 450, "overlap": 50}
LONG = " ".join(f"Sentence {i} says the high-pressure compressor loses efficiency over many cycles."
                for i in range(200))
HEADER = ("| doc_id | title | authors | URL | license (exact text) | date retrieved | local path "
          "| doc_type | redistribute? | included? | notes |\n" + "|---" * 11 + "|\n")


def _chunk(**kw):
    text = kw.pop("text", "Ps30 rises as the HPC degrades.")
    rec = {"chunk_id": "doc_a-0000", "doc_id": "doc_a", "title": "T", "source_url": "u",
           "license": "L", "doc_type": "paper", "text": text, "n_tokens": approx_tokens(text),
           "text_sha256": sha256_text(text), "local_only": False}
    rec.update(kw)
    return Chunk(**rec)


def test_schema_accepts_a_valid_chunk():
    assert _chunk().chunk_id == "doc_a-0000"


@pytest.mark.parametrize("bad", [
    {"chunk_id": "doc_b-0000"}, {"chunk_id": "doc_a-1"}, {"text_sha256": "0" * 64},
    {"component_tags": ["HPT"]}, {"sensor_tags": ["s22"]}, {"fault_mode_tags": ["engine_91"]},
    {"doc_id": ""}, {"unexpected": 1}, {"text": ""},
])
def test_schema_rejects_bad_chunks(bad):
    with pytest.raises(ValidationError):
        _chunk(**bad)


def test_chunk_lengths_stay_within_bounds():
    drafts = chunk_blocks([Block(LONG, 1, None)], min_tokens=300, max_tokens=450)
    assert len(drafts) > 3
    assert all(d.n_tokens <= 450 for d in drafts)
    assert all(d.n_tokens >= 300 for d in drafts[:-1])


def test_each_chunk_starts_with_the_tail_of_the_previous_one():
    drafts = chunk_blocks([Block(LONG, 1, None)], 300, 450, 50)
    for a, b in itertools.pairwise(drafts):
        tail = b.text.split("\n\n")[0]
        assert " ".join(a.text.split()).endswith(" ".join(tail.split()))
        assert approx_tokens(tail) >= 50


def test_no_overlap_is_carried_across_a_heading():
    first = ""
    while approx_tokens(first) < 350:  # a first section long enough to close its own chunk
        first += "The fan speed drifts slowly while the core speed stays steady. "
    second = "A new section starts here with its own words."
    drafts = chunk_blocks([Block(first.strip(), None, "First"), Block(second, None, "Second")],
                          300, 450, 50)
    assert [d.section for d in drafts] == ["First", "Second"]
    assert drafts[1].text == second


def test_a_short_trailing_section_joins_the_previous_chunk():
    drafts = chunk_blocks([Block("Short intro words here.", None, "Intro"),
                           Block("Another short part.", None, "Next")], 300, 450, 50)
    assert len(drafts) == 1 and drafts[0].section == "Intro"


def test_long_tables_are_split_between_rows_with_the_header_repeated():
    rows = "\n".join(f"| s{i % 21 + 1} | symbol | a fairly long description of sensor number {i} | unit |"
                     for i in range(60))
    table = "| ID | Symbol | Description | Unit |\n|---|---|---|---|\n" + rows
    drafts = chunk_blocks([Block(table, None, "Sensor table")], 300, 450, 50)
    assert len(drafts) > 1
    for d in drafts:
        assert d.text.startswith("| ID | Symbol | Description | Unit |\n|---|---|---|---|")
        assert all(line.startswith("|") for line in d.text.splitlines())


def test_tagging_rules():
    assert sensor_tags("Ps30 and Nf_dmd, also s11") == ["s11", "s18"]
    assert "s8" not in sensor_tags("Nf_dmd")
    assert sensor_tags("graphite and Phi") == []           # symbols are matched as whole tokens
    assert component_tags("High-pressure compressor degradation raises T30") == ["HPC"]
    assert fault_mode_tags("high-pressure compressor degradation") == ["HPC_degradation"]
    assert fault_mode_tags("fan degradation") == ["fan_degradation"]
    assert component_tags("HPT coolant bleed") == ["Cooling"]  # HPT has no tag in the vocabulary


def test_clean_text_fixes_hyphenation_ligatures_and_line_wraps():
    assert clean_text("degrada-\ntion of the eﬃciency\nis shown") == \
        "degradation of the efficiency is shown"


def test_markdown_loader_keeps_sections_and_drops_front_matter(tmp_path):
    p = tmp_path / "note.md"
    p.write_text("---\ndoc_id: note\n---\n# Title\n\nIntro text here.\n\n## Part two\n\nMore words.\n",
                 encoding="utf-8")
    blocks = load_markdown(p)
    assert [(b.section, b.text) for b in blocks] == [("Title", "Intro text here."),
                                                     ("Part two", "More words.")]


def _make_kb(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    kb = tmp_path / "kb"
    (kb / "raw").mkdir(parents=True)
    (kb / "authored").mkdir()
    (kb / "authored" / "note.md").write_text(
        "# Note\n\n" + LONG[:3000] + "\n\n## Sensors\n\nPs30 and T30 describe the HPC outlet.\n",
        encoding="utf-8")
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(72, 72, 540, 760),
                        "Fan degradation lowers Nf. " * 40, fontsize=10)
    doc.save(str(kb / "raw" / "paper.pdf"))
    (kb / "SOURCES.md").write_text(
        "# SOURCES\n\n" + HEADER +
        "| note | A note | Us | (authored) | project | 2026-11-10 | kb/authored/note.md "
        "| synthesized_note | yes | yes | |\n"
        "| paper | A paper | Them | http://x | unverified | 2026-11-10 | kb/raw/paper.pdf "
        "| paper | no | yes, local use only | option B |\n", encoding="utf-8")
    return kb


def test_sources_parser_reads_flags(tmp_path):
    kb = _make_kb(tmp_path)
    rows = {s.doc_id: s for s in read_sources(kb / "SOURCES.md")}
    assert rows["note"].redistribute and rows["note"].included
    assert not rows["paper"].redistribute and rows["paper"].included


def test_build_is_deterministic_and_keeps_local_only_chunks_apart(tmp_path):
    kb = _make_kb(tmp_path)
    digests = []
    for _ in range(2):
        build(kb, tmp_path / "results", CFG, root=tmp_path)
        digests.append([hashlib.sha256((kb / "processed" / n).read_bytes()).hexdigest()
                        for n in ("chunks.jsonl", "chunks_local.jsonl")])
    assert digests[0] == digests[1]
    shared = [Chunk(**json.loads(x)) for x in (kb / "processed" / "chunks.jsonl").open()]
    local = [Chunk(**json.loads(x)) for x in (kb / "processed" / "chunks_local.jsonl").open()]
    assert shared and local
    assert all(c.doc_id == "note" and not c.local_only for c in shared)
    assert all(c.doc_id == "paper" and c.local_only for c in local)
    ids = [c.chunk_id for c in shared + local]
    assert len(ids) == len(set(ids))
    assert "fan_degradation" in local[0].fault_mode_tags and "s8" in local[0].sensor_tags


def test_missing_listed_file_is_an_error(tmp_path):
    kb = _make_kb(tmp_path)
    (kb / "authored" / "note.md").unlink()
    with pytest.raises(FileNotFoundError):
        build(kb, tmp_path / "results", CFG, root=tmp_path)


def test_back_matter_heading_detection():
    from engineiq.rag.ingest import is_back_matter_start

    assert is_back_matter_start("REFERENCES", 9, 10)
    assert is_back_matter_start("R EFERENCES", 9, 10)          # small caps split by the PDF
    assert is_back_matter_start("Author Contributions: Conceptualization, A.B.", 13, 14)
    assert not is_back_matter_start("Acknowledgments", 2, 47)    # front matter of a report
    assert not is_back_matter_start("These references show", 9, 10)


def test_sensor_trends_direction_on_toy_data():
    import pandas as pd

    from engineiq.data.schema import COLUMNS
    from engineiq.rag.sensor_trends import sensor_trends

    rows = []
    for unit in (1, 2):
        for cycle in range(1, 31):
            r = dict.fromkeys(COLUMNS, 0.0)
            r.update(unit=unit, cycle=cycle, s2=float(cycle), s7=-float(cycle))
            rows.append(r)
    t = sensor_trends(pd.DataFrame(rows), 1e-6).set_index("sensor")
    assert set(t.index) == {"s2", "s7"}                      # constant sensors dropped
    assert t.loc["s2", "frac_engines_rising"] == 1.0 and t.loc["s2", "spearman_vs_rul"] < 0
    assert t.loc["s7", "frac_engines_rising"] == 0.0 and t.loc["s7", "median_change"] == -20.0
