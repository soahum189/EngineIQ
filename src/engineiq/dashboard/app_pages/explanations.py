"""Page 6: Explanations (live & saved), prompt history, failures, and human spot-check."""
from __future__ import annotations

import os
from functools import partial
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui
from engineiq.dashboard import data_access as da
from engineiq.rag.prompts import load_prompt

API = os.environ.get("ENGINEIQ_API", "http://127.0.0.1:8000")
STATE_COLORS = {"Healthy": "green", "Warning": "orange", "Critical": "red"}
RULE_DESCRIPTIONS = {
    "R1": "JSON output parses and matches Explanation schema",
    "R2": "Every cited chunk ID exists in the knowledge base",
    "R3": "Every cited chunk ID was retrieved for this request",
    "R4": "Every finding has at least one citation (or insufficient_evidence)",
    "R5": "Numbers, health state, and summary sensors match prediction/evidence",
    "R6": "No ungrounded manual or regulator references",
    "R7": "Simulation disclaimer appended by code",
}


def _api_healthy() -> bool:
    try:
        r = requests.get(f"{API}/v1/health", timeout=1.5)
        return r.status_code == 200
    except Exception:
        return False


def _fetch_engines(dataset: str) -> list[int]:
    if _api_healthy():
        try:
            r = requests.get(f"{API}/v1/engines", params={"dataset": dataset}, timeout=5)
            if r.status_code == 200:
                return [int(u) for u in r.json()["unit_ids"]]
        except Exception:
            pass
    return list(range(1, 101))


def _chunk_text_map() -> dict[str, dict]:
    res = ui.cached_kb_chunks()
    if not res.ok:
        return {}
    return {
        c.chunk_id: {
            "text": c.text,
            "title": c.title,
            "doc_id": c.doc_id,
            "page": c.page,
            "license": c.license,
            "source_url": c.source_url,
        }
        for c in res.data
    }


def _render_validator_rules(passed: bool, errors: list[str], has_disclaimer: bool) -> None:
    failed_rules = set()
    for err in errors:
        prefix = err.split()[0] if err else ""
        if prefix in RULE_DESCRIPTIONS:
            failed_rules.add(prefix)
    rows = []
    for code, desc in RULE_DESCRIPTIONS.items():
        if code == "R7":
            ok = has_disclaimer
        elif not passed and not failed_rules:
            ok = False
        else:
            ok = code not in failed_rules
        rows.append({"rule": code, "status": "PASS" if ok else "FAIL", "check": desc})
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        alt="Validator checks R1 through R7",
    )


def _render_explanation_record(rec: dict, chunk_map: dict[str, dict], from_cache_override: bool | None = None) -> None:
    status = rec.get("status", "unavailable")
    badge = {"ok": "green", "insufficient_evidence": "orange", "unavailable": "red"}.get(status, "gray")
    val = rec.get("validator", {})
    llm = rec.get("llm", {})
    from_cache = llm.get("from_cache", False) if from_cache_override is None else from_cache_override
    latency = llm.get("latency_s")
    lat_str = f"{latency:.1f}s" if isinstance(latency, (int, float)) else "—"

    st.markdown(
        f"**Status:** :{badge}[{status}] · **Validator:** "
        f"{'passed' if val.get('passed') else 'FAILED'} · **Attempts:** {val.get('attempts', '—')} · "
        f"**Model:** `{llm.get('provider', '—')} / {llm.get('model', '—')}` · "
        f"**Prompt:** `{llm.get('prompt_version', '—')}` · **Latency:** {lat_str} · "
        f"**From cache:** {'yes' if from_cache else 'no'}"
    )

    if status == "unavailable":
        st.error("Explanation unavailable", title="Explanation unavailable", icon=":material/error:")
        for err in val.get("errors", []):
            st.write("- " + err)
        return

    if rec.get("summary"):
        with st.container(border=True):
            st.markdown("**Summary**")
            st.write(rec["summary"])

    findings = rec.get("findings", [])
    if findings:
        st.markdown("**Findings with citations**")
        for f in findings:
            cits = " ".join(f"`{c}`" for c in f.get("citations", []))
            st.markdown(f"- {f['claim']} {cits}")

    caveats = rec.get("caveats", [])
    if caveats:
        st.markdown("**Caveats**")
        for c in caveats:
            st.caption("• " + c)

    if val.get("errors"):
        with st.expander("Validator errors"):
            for err in val["errors"]:
                st.write("- " + err)

    st.markdown("**Validator checklist (R1–R7)**")
    _render_validator_rules(bool(val.get("passed")), val.get("errors", []), bool(rec.get("disclaimer")))

    retrieved = rec.get("retrieved", [])
    if retrieved:
        st.markdown("**Retrieved chunks (top-5 RRF)**")
        ret_rows = []
        for r in retrieved:
            cid = r["chunk_id"]
            info = chunk_map.get(cid, {})
            ret_rows.append({
                "chunk_id": cid,
                "score": r.get("score"),
                "dense_rank": r.get("dense_rank"),
                "bm25_rank": r.get("bm25_rank"),
                "title": info.get("title", ""),
                "text": info.get("text", "(chunk text unavailable)"),
            })
        ui.show_table(
            pd.DataFrame(ret_rows),
            csv_filename="retrieved_chunks.csv",
            alt_text="Retrieved knowledge base chunks with score, dense rank, BM25 rank, and text",
            key=f"ret_chunks_{rec.get('dataset')}_{rec.get('model')}_{rec.get('unit_id')}_{len(ret_rows)}",
        )
        for row in ret_rows:
            with st.expander(f"`{row['chunk_id']}` — {row['title']} (score {row['score']})"):
                st.write(row["text"])

    if rec.get("disclaimer"):
        st.caption(rec["disclaimer"])


ui.show_permanent_banner()
st.info(ui.EXPLANATION_VALIDATION_NOTICE, title="Explanation validation scope", icon=":material/info:")

chunk_map = _chunk_text_map()
tab_explore, tab_saved, tab_spot = st.tabs(["Explore & generate", "Saved explanations & prompt history", "Human spot-check"])

# ================================================================== Tab 1: Explore & generate
with tab_explore:
    api_up = _api_healthy()
    if not api_up:
        st.info(
            f"FastAPI service at `{API}` is not running. Showing saved predictions and saved explanations from `results/`. "
            "Start the API with `python tasks.py serve` for live `/v1/predict` and `/v1/explain` calls.",
            title="API offline — saved-results mode",
            icon=":material/info:",
        )

    with st.container(horizontal=True, vertical_alignment="bottom"):
        dataset = st.segmented_control("Dataset", ["FD001", "FD003"], default="FD001", key="exp_ds") or "FD001"
        avail_models = da.available_models_with_predictions(dataset) or ["gru"]
        default_model = "gru" if "gru" in avail_models else avail_models[0]
        model = st.selectbox(
            "Model",
            avail_models,
            index=avail_models.index(default_model),
            format_func=lambda m: ch.MODEL_LABELS.get(m, m),
            key="exp_model",
        )
        units = _fetch_engines(dataset)
        default_unit_idx = units.index(34) if 34 in units else 0
        unit_id = int(st.selectbox("Test engine (1–100)", units, index=default_unit_idx, key="exp_unit"))
    live_mode = st.checkbox("generate live (needs Ollama)", value=False, key="exp_live")

    force_regen = False
    run_live_clicked = False
    if live_mode:
        lc1, lc2 = st.columns([1.4, 1], vertical_alignment="bottom")
        force_regen = lc1.checkbox("Bypass saved cache (force fresh Ollama call)", value=False, key="exp_force")
        run_live_clicked = lc2.button("Run live explanation", type="primary", icon=":material/play_arrow:", width="stretch", key="exp_run_btn")

    # Prediction & attribution (from API if online, else from saved Phase 5/6/11 results)
    pred_data: dict | None = None
    if api_up:
        try:
            pr = requests.post(
                f"{API}/v1/predict",
                json={"dataset": dataset, "model": model, "unit_id": unit_id, "seed": 42},
                timeout=60,
            )
            if pr.status_code == 200:
                pred_data = pr.json()
        except Exception:
            pred_data = None

    saved_all_res = da.load_saved_test_predictions_for_engine(dataset, unit_id)
    if pred_data is None and saved_all_res.ok:
        sdf = saved_all_res.data
        row = sdf[(sdf["model"] == model) & (sdf["seed"] == 42)]
        if len(row):
            r0 = row.iloc[0]
            from engineiq.evaluation.health import classify

            occ_res = da.load_saved_occlusion_for_engine(dataset, model, 42, unit_id)
            top_s = []
            if occ_res.ok:
                for _, orow in occ_res.data.iterrows():
                    top_s.append({
                        "feature": orow["feature"],
                        "kind": "operating_setting" if str(orow["feature"]).startswith("op") else "sensor",
                        "delta_cycles": float(orow["delta_cycles"]),
                    })
            pred_data = {
                "dataset": dataset,
                "model": model,
                "seed": 42,
                "unit_id": unit_id,
                "rul_pred": float(r0["rul_pred"]),
                "rul_lo": float(r0["rul_lo"]),
                "rul_hi": float(r0["rul_hi"]),
                "interval_level": 0.90,
                "health_state": str(classify([float(r0["rul_pred"])])[0]),
                "official_true_rul": float(r0["true_rul_raw"]),
                "top_sensors": top_s,
            }

    if pred_data is None:
        st.error(f"Could not load prediction for {dataset} / {model} / unit {unit_id}.")
    else:
        state = pred_data["health_state"]
        st.markdown(f"### Health state: :{STATE_COLORS.get(state, 'gray')}[{state}]")
        st.caption("Thresholds: Healthy > 100 cycles · Warning 30 to 100 cycles · Critical < 30 cycles")
        with st.grid(4, gap="medium"):
            st.metric("Predicted RUL (cycles)", f"{pred_data['rul_pred']:.1f}", border=True, height="stretch")
            st.metric("90% conformal interval", f"{pred_data['rul_lo']:.1f} to {pred_data['rul_hi']:.1f}", border=True, height="stretch")
            st.metric("Official true RUL (cycles)", f"{pred_data['official_true_rul']:.0f}", border=True, height="stretch")
            st.metric("Model (seed 42)", ch.MODEL_LABELS.get(model, model), border=True, height="stretch")

        st.markdown("**Top attributed sensors (occlusion)**")
        top_df = pd.DataFrame(pred_data["top_sensors"])
        if len(top_df):
            top_df["effect"] = top_df["delta_cycles"].apply(lambda d: "pushing RUL up" if d < 0 else "pushing RUL down")
        ui.show_table(
            top_df,
            csv_filename=f"top_sensors_{dataset}_{model}_unit{unit_id}.csv",
            alt_text="Top attributed sensors by occlusion for the chosen engine",
            key=f"top_sens_{dataset}_{model}_{unit_id}",
        )

    if saved_all_res.ok:
        st.markdown("**Saved predictions across all four models for this test engine**")
        st.caption(
            "Note: Saved Phase 5 test predictions store only the final 30-cycle window per official test engine "
            "(cycle-by-cycle trajectories are available for validation engines on the Accuracy page)."
        )
        ui.show_chart(
            ch.engine_model_comparison_altair(saved_all_res.data, dataset, unit_id),
            partial(ch.engine_model_comparison_png, saved_all_res.data, dataset, unit_id),
            png_filename=f"{dataset}_unit{unit_id}_model_comparison.png",
            alt_text=f"Mean predictions and 90% intervals across all four models for {dataset} unit {unit_id}",
            what_this_shows="Comparison of saved predictions and 90% conformal intervals across the four models against the official true RUL.",
            key=f"eng_cmp_{dataset}_{unit_id}",
        )

    st.subheader("Evidence-grounded explanation")
    if live_mode:
        if run_live_clicked:
            if not api_up:
                st.error(
                    f"Explanation unavailable: FastAPI service not reachable at {API}. Start it with `python tasks.py serve`.",
                    title="Explanation unavailable",
                    icon=":material/error:",
                )
            else:
                with st.status("Running retrieval + Ollama generation (30–120s on CPU)...", expanded=True) as status_box:
                    try:
                        resp = requests.post(
                            f"{API}/v1/explain",
                            json={
                                "dataset": dataset,
                                "model": model,
                                "unit_id": unit_id,
                                "seed": 42,
                                "use_cache": not force_regen,
                            },
                            timeout=320,
                        )
                        if resp.status_code == 200:
                            status_box.update(label="Explanation complete", state="complete")
                            b = resp.json()
                            exp = b["explanation"]
                            rec_view = {
                                "dataset": dataset,
                                "model": model,
                                "unit_id": unit_id,
                                "status": exp["status"],
                                "summary": exp.get("summary"),
                                "findings": exp.get("findings", []),
                                "caveats": exp.get("caveats", []),
                                "validator": exp.get("validator", {}),
                                "llm": exp.get("llm", {}),
                                "retrieved": exp.get("retrieved", []),
                                "disclaimer": b.get("disclaimer", ""),
                            }
                            _render_explanation_record(rec_view, chunk_map)
                        else:
                            detail = resp.json().get("detail", resp.text) if resp.headers.get("content-type", "").startswith("application/json") else resp.text
                            status_box.update(label="Explanation unavailable", state="error")
                            st.error(
                                f"Explanation unavailable ({resp.status_code}): {detail}",
                                title="Explanation unavailable",
                                icon=":material/error:",
                            )
                    except requests.Timeout:
                        status_box.update(label="Explanation timed out", state="error")
                        st.error(
                            "Explanation unavailable: request timed out waiting for Ollama on CPU.",
                            title="Explanation unavailable",
                            icon=":material/error:",
                        )
                    except Exception as exc:
                        status_box.update(label="Explanation unavailable", state="error")
                        st.error(
                            f"Explanation unavailable: {exc}",
                            title="Explanation unavailable",
                            icon=":material/error:",
                        )
        else:
            st.info("Click **Run live explanation** above to call `/v1/explain` (Ollama must be running in a second terminal).")
    else:
        saved_exp = da.load_saved_explanation(dataset, model, 42, unit_id)
        if saved_exp.ok:
            _render_explanation_record(saved_exp.data, chunk_map, from_cache_override=True)
        else:
            st.info(
                f"No saved explanation exists for `{dataset} / {model} / seed 42 / unit {unit_id}`. "
                "The 17 saved Phase 10 explanations are for `gru` (seed 42). "
                "Check **generate live (needs Ollama)** above to generate an explanation for this model/engine.",
                title="No saved explanation for this selection",
                icon=":material/info:",
            )

# ================================================================== Tab 2: Saved explanations & prompt history
with tab_saved:
    st.subheader("Saved Phase 10 explanations")
    saved_items = da.list_saved_explanations()
    if saved_items:
        s_df = pd.DataFrame(saved_items)[
            ["file", "dataset", "model", "seed", "unit_id", "status", "prompt_version", "validator_passed", "attempts", "rul_pred"]
        ]
        ui.show_table(
            s_df,
            csv_filename="saved_explanations_index.csv",
            alt_text="List of all saved Phase 10 explanation JSON files",
            key="saved_exp_index",
        )
        chosen_file = st.selectbox("Inspect saved explanation file", [r["file"] for r in saved_items], key="inspect_saved_file")
        chosen_meta = next(r for r in saved_items if r["file"] == chosen_file)
        if str(chosen_meta.get("prompt_version", "")).startswith("explain_v3"):
            st.info("Note: This file is the earlier `v3` passing explanation (restored from `phase10_v3_backup`).")
        rec_res = da.read_json_safe(Path(chosen_meta["path"]))
        if rec_res.ok:
            _render_explanation_record(rec_res.data, chunk_map, from_cache_override=True)
        else:
            ui.show_load_error(rec_res)
    else:
        st.info("No saved explanation JSON files found under `results/phase10/explanations/`.")

    st.subheader("Phase 10 summary per engine (`summary.csv`)")
    st.caption(
        "Note: `results/phase10/summary.json` is intentionally not shown as a single pass-rate headline because it mixes "
        "debug-era failures from prompts v1–v3 and Ollama-down errors into its denominator. Per-engine saved results are shown below."
    )
    sum_res = ui.cached_csv("results/phase10/summary.csv")
    if sum_res.ok:
        ui.show_table(
            sum_res.data,
            csv_filename="phase10_summary.csv",
            alt_text="Per-engine Phase 10 summary table",
            key="p10_summary_csv",
        )
    else:
        ui.show_load_error(sum_res)

    st.subheader("Prompt history")
    prompt_notes = {
        "explain_v1": "Initial prompt; failed R5 (wrote engine number in summary).",
        "explain_v2": "Forbade engine numbers; failed R2 (cited bare chunk numbers instead of full chunk IDs).",
        "explain_v3": "Required full chunk IDs; 5 of 7 passed (health state missing or wrong on 2).",
        "explain_v4": "Active prompt; rule 5 copies RUL, interval, and health state word. 10 of 10 passed on unseen engines; 6 of 7 on tuned-on rerun.",
    }
    ph_rows = []
    for p in sorted((da.REPO_ROOT / "prompts").glob("explain_v*.txt")):
        loaded = load_prompt(p)
        ph_rows.append({
            "prompt": p.stem,
            "version_hash": loaded.version,
            "file": str(p.relative_to(da.REPO_ROOT)),
            "outcome": prompt_notes.get(p.stem, ""),
        })
    ui.show_table(
        pd.DataFrame(ph_rows),
        csv_filename="prompt_history.csv",
        alt_text="Prompt versions v1 through v4 with SHA-256 version hashes and validation outcomes",
        key="prompt_hist_tbl",
    )

    st.subheader("Logged failures (`failures.jsonl`)")
    fail_res = ui.cached_jsonl("results/phase10/failures.jsonl")
    if fail_res.ok:
        fail_rows = []
        for f in fail_res.data:
            v = f.get("validator", {})
            l = f.get("llm", {})
            fail_rows.append({
                "dataset": f.get("dataset"),
                "model": f.get("model"),
                "seed": f.get("seed"),
                "unit_id": f.get("unit_id"),
                "attempts": v.get("attempts"),
                "errors": " | ".join(v.get("errors", [])),
                "prompt_version": l.get("prompt_version"),
                "llm_model": l.get("model"),
                "generated_at": l.get("generated_at"),
            })
        ui.show_table(
            pd.DataFrame(fail_rows),
            csv_filename="phase10_failures.csv",
            alt_text="Logged Phase 10 validation and LLM failures",
            key="p10_failures_tbl",
        )
    else:
        ui.show_load_error(fail_res)

# ================================================================== Tab 3: Human spot-check
with tab_spot:
    st.subheader("Human spot-check (`results/phase10/spot_check.csv`)")
    spot_path = da.REPO_ROOT / "results" / "phase10" / "spot_check.csv"
    spot_res = da.read_csv_safe(spot_path, keep_default_na=False)
    if not spot_res.ok:
        ui.show_load_error(spot_res)
    else:
        spot_df = spot_res.data.copy()
        norm_vals = spot_df["reasoning_acceptable"].astype(str).str.strip().str.lower()
        n_yes = int((norm_vals == "yes").sum())
        n_no = int((norm_vals == "no").sum())
        n_pending = int(len(spot_df) - n_yes - n_no)
        with st.grid(3, gap="medium"):
            st.metric("Rated yes", n_yes, border=True, height="stretch")
            st.metric("Rated no", n_no, border=True, height="stretch")
            st.metric("Unrated", n_pending, border=True, height="stretch")

        st.markdown("**Side-by-side explanation and cited chunks**")
        sel_spot_file = st.selectbox("Select explanation to review", spot_df["file"].tolist(), key="spot_sel_file")
        row_idx = int(spot_df.index[spot_df["file"] == sel_spot_file][0])
        exp_rec_res = da.read_json_safe(da.REPO_ROOT / "results" / "phase10" / "explanations" / sel_spot_file)

        left, right = st.columns(2)
        with left:
            with st.container(border=True):
                st.markdown("**Explanation**")
                if exp_rec_res.ok:
                    er = exp_rec_res.data
                    st.write(er.get("summary", ""))
                    for f in er.get("findings", []):
                        cits = " ".join(f"`{c}`" for c in f.get("citations", []))
                        st.markdown(f"- {f['claim']} {cits}")
                    for c in er.get("caveats", []):
                        st.caption("Caveat: " + c)
                else:
                    ui.show_load_error(exp_rec_res)
        with right:
            with st.container(border=True):
                st.markdown("**Cited chunks**")
                if exp_rec_res.ok:
                    cited = exp_rec_res.data.get("citations", [])
                    if not cited:
                        st.caption("No citations recorded.")
                    for c in cited:
                        cid = c["chunk_id"]
                        info = chunk_map.get(cid, {})
                        st.markdown(f"**`{cid}`** — {c.get('title', '')}")
                        st.write(info.get("text", "(chunk text unavailable)"))

        st.markdown("**Edit ratings and save to `spot_check.csv`**")
        edited_spot = st.data_editor(
            spot_df,
            hide_index=True,
            disabled=["file", "dataset", "model", "unit_id", "status", "summary", "citations_valid"],
            column_config={
                "reasoning_acceptable": st.column_config.SelectboxColumn(
                    "reasoning_acceptable",
                    options=["", "yes", "no"],
                    required=False,
                ),
                "notes": st.column_config.TextColumn("notes"),
            },
            alt="Editable human spot-check ratings table",
            key="spot_editor",
        )
        c_save, c_dl = st.columns([1, 1])
        if c_save.button("Save spot-check CSV", type="primary", icon=":material/save:", key="save_spot_btn"):
            try:
                da.save_spot_check(edited_spot, spot_path)
                st.cache_data.clear()
                st.success(f"Saved UTF-8 ratings to `{spot_path.relative_to(da.REPO_ROOT)}`.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save spot_check.csv: {exc}")
        c_dl.download_button(
            "Download spot_check.csv",
            data=edited_spot.to_csv(index=False).encode("utf-8"),
            file_name="spot_check.csv",
            mime="text/csv",
            icon=":material/download:",
            key="dl_spot_csv",
        )
