"""Page 5: Retrieval and knowledge base — metrics, paired tests, KB stats, chunk browser, examples."""
from __future__ import annotations

from functools import partial

import pandas as pd
import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui

ui.show_permanent_banner()

ret_res = ui.cached_csv("results/phase9/retrieval_metrics.csv")
pair_res = ui.cached_csv("results/phase9/retrieval_paired.csv")
kb_res = ui.cached_json("results/phase8/kb_stats.json")
ex_res = ui.cached_jsonl("results/phase9/example_retrievals.jsonl")
chunks_res = ui.cached_kb_chunks()

st.subheader("Retrieval evaluation (20 draft gold queries)")
c1, c2 = st.columns(2)
with c1:
    if ret_res.ok:
        ui.show_table(
            ret_res.data,
            csv_filename="retrieval_metrics.csv",
            alt_text="Retrieval metrics (recall@1/3/5, MRR, nDCG@5) for BM25, dense, and RRF",
            key="ret_metrics",
        )
    else:
        ui.show_load_error(ret_res)
with c2:
    if pair_res.ok:
        pdf = pair_res.data
        any_sig = bool(pdf["ci_excludes_zero"].astype(bool).any()) if "ci_excludes_zero" in pdf.columns else False
        if not any_sig:
            st.info(
                "No clear RRF win: all paired 95% confidence intervals include zero on the 20 draft gold queries.",
                title="Paired comparison summary",
                icon=":material/info:",
            )
        ui.show_table(
            pdf,
            csv_filename="retrieval_paired.csv",
            alt_text="Paired bootstrap differences between RRF and single retrievers",
            key="ret_paired",
        )
    else:
        ui.show_load_error(pair_res)

st.subheader("Knowledge base statistics (Phase 8)")
if kb_res.ok:
    kb = kb_res.data
    with st.grid(4, gap="medium"):
        st.metric("Documents", kb.get("documents", "—"), border=True, height="stretch")
        st.metric("Total chunks", kb.get("chunks", "—"), border=True, height="stretch")
        st.metric("Median tokens", kb.get("tokens_median", "—"), border=True, height="stretch")
        st.metric("Chunks < min tokens", kb.get("chunks_below_min_tokens", "—"), border=True, height="stretch")

    per_doc = kb.get("chunks_per_document", {})
    if per_doc:
        ui.show_chart(
            ch.kb_chunks_per_doc_altair(per_doc),
            partial(ch.kb_chunks_per_doc_png, per_doc),
            png_filename="kb_chunks_per_document.png",
            alt_text="Bar chart of chunk count per knowledge base document",
            what_this_shows="Number of chunks contributed by each of the 13 curated documents in the knowledge base.",
            key="kb_doc_chart",
        )
        doc_df = pd.DataFrame([{"doc_id": k, "chunks": v} for k, v in per_doc.items()])
        ui.show_table(
            doc_df,
            csv_filename="kb_chunks_per_document.csv",
            alt_text="Chunks per knowledge base document",
            key="kb_doc_tbl",
        )
else:
    ui.show_load_error(kb_res)

st.subheader("Chunk browser")
if chunks_res.ok:
    chunks = chunks_res.data
    rows = [
        {
            "chunk_id": c.chunk_id,
            "doc_id": c.doc_id,
            "title": c.title,
            "doc_type": c.doc_type,
            "page": c.page,
            "license": c.license,
            "source_url": c.source_url,
            "text": c.text,
        }
        for c in chunks
    ]
    cdf = pd.DataFrame(rows)
    fc1, fc2 = st.columns([2, 1])
    query = fc1.text_input("Search chunks (id, title, or text)", placeholder="e.g. Ps30 or s11 or HPC", key="kb_search")
    docs = ["All"] + sorted(cdf["doc_id"].unique().tolist())
    sel_doc = fc2.selectbox("Filter by document", docs, key="kb_doc_filter")
    view = cdf
    if sel_doc != "All":
        view = view[view["doc_id"] == sel_doc]
    if query.strip():
        ql = query.strip().lower()
        mask = (
            view["chunk_id"].str.lower().str.contains(ql, na=False)
            | view["title"].str.lower().str.contains(ql, na=False)
            | view["text"].str.lower().str.contains(ql, na=False)
        )
        view = view[mask]
    st.caption(f"Showing {len(view)} of {len(cdf)} chunks")
    ui.show_table(
        view,
        csv_filename="kb_chunks_filtered.csv",
        alt_text="Searchable table of knowledge base chunks with title, source, license, and text",
        key="kb_chunks_tbl",
    )
else:
    ui.show_load_error(chunks_res)

st.subheader("Example retrievals (Phase 9)")
if ex_res.ok:
    ex_rows = []
    for item in ex_res.data:
        ex_rows.append({
            "dataset": item.get("dataset"),
            "model": item.get("model"),
            "example": item.get("example"),
            "test_unit": item.get("test_unit"),
            "predicted_rul": item.get("predicted_rul"),
            "health_state": item.get("health_state"),
            "top_sensors": ", ".join(f"{s[0]} ({s[1]:+.1f})" for s in item.get("top_sensors", [])),
            "retrieved_ids": ", ".join(r["chunk_id"] for r in item.get("retrieved", [])),
        })
    ui.show_table(
        pd.DataFrame(ex_rows),
        csv_filename="example_retrievals.csv",
        alt_text="Saved Phase 9 example retrievals across models and health states",
        key="ex_ret_tbl",
    )
else:
    ui.show_load_error(ex_res)
