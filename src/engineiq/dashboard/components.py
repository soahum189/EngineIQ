"""Shared Streamlit UI helpers: mandatory notices, cached loaders, tables, and charts."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import altair as alt
import pandas as pd
import streamlit as st

from engineiq.dashboard import data_access as da

PERMANENT_BANNER = (
    "Simulated C-MAPSS data. Research prototype. Not for maintenance or safety decisions."
)
NO_WINNER_NOTICE = (
    "No accuracy winner: paired engine-bootstrap tests show 0 of 24 model-pair comparisons "
    "are distinguishable on the official test sets (FD001 and FD003, raw and capped labels)."
)
RELEVANCE_NOTICE = (
    "Relevance labels were assigned by an LLM (Claude), single annotator, not human-reviewed."
)
EXPLANATION_VALIDATION_NOTICE = (
    "Validation checks that citations exist and that numbers and health state match. "
    "It does not verify that the reasoning is correct."
)
COMPONENT_MAP_NOTICE = (
    "The sensor-to-component map is the authors' judgment and has not been reviewed by a "
    "domain expert (low-confidence sensors s6, s10, s12, s15, s17)."
)


def show_permanent_banner() -> None:
    st.warning(PERMANENT_BANNER, title="Research prototype notice", icon=":material/warning:")


def show_load_error(res: da.LoadResult) -> None:
    st.error(res.error or f"file not found: {res.path}", icon=":material/error:")


@st.cache_data(ttl=60)
def cached_text(rel_path: str) -> da.LoadResult:
    return da.read_text_utf8_fallback(da.REPO_ROOT / rel_path)


@st.cache_data(ttl=60)
def cached_csv(rel_path: str) -> da.LoadResult:
    return da.read_csv_safe(da.REPO_ROOT / rel_path)


@st.cache_data(ttl=60)
def cached_json(rel_path: str) -> da.LoadResult:
    return da.read_json_safe(da.REPO_ROOT / rel_path)


@st.cache_data(ttl=60)
def cached_jsonl(rel_path: str) -> da.LoadResult:
    return da.read_jsonl_safe(da.REPO_ROOT / rel_path)


@st.cache_data(ttl=60)
def cached_yaml(rel_path: str) -> da.LoadResult:
    return da.read_yaml_safe(da.REPO_ROOT / rel_path)


@st.cache_data(ttl=300)
def cached_kb_chunks() -> da.LoadResult:
    return da.load_kb_chunks_safe(da.REPO_ROOT)


@st.cache_data(ttl=60)
def cached_zip_bytes() -> bytes:
    return da.build_results_zip(da.REPO_ROOT)


def show_table(
    df: pd.DataFrame,
    csv_filename: str,
    alt_text: str,
    key: str,
    column_config: dict | None = None,
) -> None:
    if df is None or len(df) == 0:
        st.info("No rows to display for the current filter.")
        return
    st.dataframe(df, hide_index=True, alt=alt_text, column_config=column_config)
    st.download_button(
        "Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=csv_filename,
        mime="text/csv",
        icon=":material/download:",
        key=f"csv_{key}",
    )


def show_chart(
    alt_chart: alt.Chart,
    png_bytes_fn: Callable[[], bytes],
    png_filename: str,
    alt_text: str,
    what_this_shows: str,
    key: str,
) -> None:
    st.caption(f"What this shows: {what_this_shows}")
    st.altair_chart(alt_chart, alt=alt_text)
    st.download_button(
        "Download PNG",
        data=png_bytes_fn(),
        file_name=png_filename,
        mime="image/png",
        icon=":material/image:",
        key=f"png_{key}",
    )


def show_saved_figure(
    rel_path: str,
    caption: str,
    alt_text: str,
    what_this_shows: str,
    key: str,
) -> None:
    p = da.REPO_ROOT / rel_path
    if not p.exists():
        st.error(f"file not found: {p}", icon=":material/error:")
        return
    raw = p.read_bytes()
    st.caption(f"What this shows: {what_this_shows}")
    st.image(raw, caption=caption, alt=alt_text)
    st.download_button(
        "Download PNG",
        data=raw,
        file_name=p.name,
        mime="image/png",
        icon=":material/image:",
        key=f"saved_png_{key}",
    )
