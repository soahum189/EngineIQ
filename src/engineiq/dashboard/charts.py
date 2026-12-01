"""Matplotlib and Altair chart builders with consistent, grayscale-safe model styling."""
from __future__ import annotations

import io
from typing import Any

import altair as alt
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")

MODEL_ORDER = ["lstm", "gru", "cnn_lstm", "lightgbm"]
MODEL_LABELS = {
    "lstm": "LSTM",
    "gru": "GRU",
    "cnn_lstm": "CNN-LSTM",
    "lightgbm": "LightGBM",
}
# Colorblind-safe Okabe-Ito palette with distinct luminance + markers + line styles for grayscale
MODEL_COLORS = {
    "lstm": "#0072B2",
    "gru": "#E69F00",
    "cnn_lstm": "#009E73",
    "lightgbm": "#D55E00",
}
MODEL_MARKERS = {
    "lstm": "o",
    "gru": "s",
    "cnn_lstm": "^",
    "lightgbm": "D",
}
MODEL_LINESTYLES = {
    "lstm": "-",
    "gru": "--",
    "cnn_lstm": ":",
    "lightgbm": "-.",
}
MODEL_HATCHES = {
    "lstm": "",
    "gru": "//",
    "cnn_lstm": "..",
    "lightgbm": "xx",
}
MODEL_SHAPES_ALTAIR = {
    "lstm": "circle",
    "gru": "square",
    "cnn_lstm": "triangle-up",
    "lightgbm": "diamond",
}


def fig_to_png_bytes(fig: plt.Figure) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _model_color_scale() -> alt.Scale:
    return alt.Scale(
        domain=[MODEL_LABELS[m] for m in MODEL_ORDER],
        range=[MODEL_COLORS[m] for m in MODEL_ORDER],
    )


def _model_shape_scale() -> alt.Scale:
    return alt.Scale(
        domain=[MODEL_LABELS[m] for m in MODEL_ORDER],
        range=[MODEL_SHAPES_ALTAIR[m] for m in MODEL_ORDER],
    )


def _prep_model_col(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "model" in out.columns:
        out["model_label"] = out["model"].map(lambda m: MODEL_LABELS.get(m, str(m)))
    return out


# ------------------------------------------------------------------ Page 2: Accuracy
def accuracy_ci_altair(df: pd.DataFrame, title: str) -> alt.Chart:
    d = _prep_model_col(df)
    base = alt.Chart(d).encode(
        x=alt.X("model_label:N", title="Model", sort=[MODEL_LABELS[m] for m in MODEL_ORDER]),
        color=alt.Color("model_label:N", title="Model", scale=_model_color_scale()),
    )
    bars = base.mark_bar(opacity=0.85).encode(
        y=alt.Y("rmse_mean:Q", title="RMSE (cycles)"),
        tooltip=[
            "dataset:N",
            "model_label:N",
            alt.Tooltip("rmse_mean:Q", title="RMSE mean (cycles)", format=".2f"),
            alt.Tooltip("rmse_ci_lo:Q", title="95% CI low", format=".2f"),
            alt.Tooltip("rmse_ci_hi:Q", title="95% CI high", format=".2f"),
            alt.Tooltip("nasa_mean:Q", title="NASA score", format=".1f"),
        ],
    )
    err = base.mark_errorbar().encode(
        y=alt.Y("rmse_ci_lo:Q", title="RMSE (cycles)"),
        y2="rmse_ci_hi:Q",
    )
    pts = base.mark_point(filled=True, size=90, color="#0F172A").encode(
        y="rmse_mean:Q",
        shape=alt.Shape("model_label:N", title="Model", scale=_model_shape_scale()),
    )
    return (bars + err + pts).properties(title=title, height=340)


def accuracy_ci_png(df: pd.DataFrame, title: str) -> bytes:
    d = _prep_model_col(df)
    d = d.set_index("model").reindex([m for m in MODEL_ORDER if m in d["model"].values]).reset_index()
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    x = np.arange(len(d))
    colors = [MODEL_COLORS[m] for m in d["model"]]
    hatches = [MODEL_HATCHES[m] for m in d["model"]]
    y = d["rmse_mean"].to_numpy(float)
    yerr = np.vstack([y - d["rmse_ci_lo"].to_numpy(float), d["rmse_ci_hi"].to_numpy(float) - y])
    bars = ax.bar(x, y, yerr=yerr, capsize=6, color=colors, edgecolor="#1E293B", linewidth=1.2)
    for bar, h in zip(bars, hatches, strict=True):
        bar.set_hatch(h)
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in d["model"]], fontsize=12)
    ax.set_ylabel("RMSE (cycles)", fontsize=12)
    ax.set_title(title, fontsize=13, pad=10)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(bars, [MODEL_LABELS[m] for m in d["model"]], title="Model", fontsize=10, frameon=True)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 3: Uncertainty
def label_ceiling_altair(df: pd.DataFrame, dataset: str) -> alt.Chart:
    d = _prep_model_col(df[df["dataset"] == dataset])
    melted = d.melt(
        id_vars=["model", "model_label"],
        value_vars=["picp_test_raw", "picp_test_capped"],
        var_name="label_type",
        value_name="coverage",
    )
    melted["label_type"] = melted["label_type"].map({
        "picp_test_raw": "Official raw test labels",
        "picp_test_capped": "Capped test labels (cap 125)",
    })
    bars = (
        alt.Chart(melted)
        .mark_bar()
        .encode(
            x=alt.X("model_label:N", title="Model", sort=[MODEL_LABELS[m] for m in MODEL_ORDER]),
            xOffset="label_type:N",
            y=alt.Y("coverage:Q", title="Empirical 90% coverage (proportion)", scale=alt.Scale(domain=[0, 1.0])),
            color=alt.Color("label_type:N", title="Evaluation target"),
            tooltip=["model_label:N", "label_type:N", alt.Tooltip("coverage:Q", format=".3f")],
        )
    )
    nominal = alt.Chart(pd.DataFrame({"y": [0.90]})).mark_rule(strokeDash=[6, 4], color="#0F172A").encode(y="y:Q")
    return (bars + nominal).properties(title=f"{dataset}: Label-ceiling effect (test raw vs capped coverage)", height=340)


def label_ceiling_png(df: pd.DataFrame, dataset: str) -> bytes:
    d = df[df["dataset"] == dataset].set_index("model").reindex(MODEL_ORDER).reset_index()
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    x = np.arange(len(d))
    w = 0.36
    b1 = ax.bar(x - w / 2, d["picp_test_raw"], width=w, label="Official raw test labels",
                color="#475569", edgecolor="#0F172A")
    b2 = ax.bar(x + w / 2, d["picp_test_capped"], width=w, label="Capped test labels (cap 125)",
                color="#009E73", edgecolor="#0F172A", hatch="//")
    ax.axhline(0.90, color="#0F172A", linestyle="--", linewidth=1.5, label="Nominal 0.90")
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in d["model"]], fontsize=12)
    ax.set_ylim(0, 1.02)
    ax.set_ylabel("Empirical coverage (proportion)", fontsize=12)
    ax.set_title(f"{dataset}: Label-ceiling effect on 90% conformal intervals", fontsize=13, pad=10)
    ax.legend(fontsize=10, frameon=True)
    ax.grid(axis="y", alpha=0.3)
    for bar in list(b1) + list(b2):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015,
                f"{bar.get_height():.3f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


def calibration_curve_altair(df: pd.DataFrame, dataset: str, split: str) -> alt.Chart:
    d = df[(df["dataset"] == dataset) & (df["split"] == split)]
    agg = _prep_model_col(d.groupby(["model", "nominal"], as_index=False).agg(empirical=("empirical", "mean")))
    diag = alt.Chart(pd.DataFrame({"x": [0.75, 1.0], "y": [0.75, 1.0]})).mark_line(
        strokeDash=[5, 5], color="#64748B"
    ).encode(x="x:Q", y="y:Q")
    lines = (
        alt.Chart(agg)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("nominal:Q", title="Nominal interval level", scale=alt.Scale(domain=[0.78, 0.97])),
            y=alt.Y("empirical:Q", title="Empirical coverage", scale=alt.Scale(domain=[0.4, 1.0])),
            color=alt.Color("model_label:N", title="Model", scale=_model_color_scale()),
            shape=alt.Shape("model_label:N", title="Model", scale=_model_shape_scale()),
            tooltip=["model_label:N", alt.Tooltip("nominal:Q", format=".2f"), alt.Tooltip("empirical:Q", format=".3f")],
        )
    )
    return (diag + lines).properties(title=f"{dataset} ({split}): Pre-conformal calibration curves", height=320)


def calibration_curve_png(df: pd.DataFrame, dataset: str, split: str) -> bytes:
    d = df[(df["dataset"] == dataset) & (df["split"] == split)]
    agg = d.groupby(["model", "nominal"], as_index=False)["empirical"].mean()
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    ax.plot([0.78, 0.97], [0.78, 0.97], "k--", linewidth=1.2, label="Ideal calibration")
    for m in MODEL_ORDER:
        sub = agg[agg["model"] == m].sort_values("nominal")
        if len(sub):
            ax.plot(
                sub["nominal"], sub["empirical"],
                color=MODEL_COLORS[m], marker=MODEL_MARKERS[m], linestyle=MODEL_LINESTYLES[m],
                linewidth=2, markersize=7, label=MODEL_LABELS[m],
            )
    ax.set_xlabel("Nominal interval level", fontsize=12)
    ax.set_ylabel("Empirical coverage", fontsize=12)
    ax.set_title(f"{dataset} ({split}): Calibration curves (before conformal widening)", fontsize=13)
    ax.legend(fontsize=10, frameon=True)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 4: Attribution
def perm_importance_altair(df: pd.DataFrame, dataset: str, model: str, top_n: int = 12) -> alt.Chart:
    sub = df[(df["dataset"] == dataset) & (df["model"] == model)]
    agg = sub.groupby(["feature", "kind"], as_index=False).agg(
        importance_mean=("importance_mean", "mean"),
        importance_std=("importance_mean", "std"),
    ).fillna(0.0).sort_values("importance_mean", ascending=False).head(top_n)
    return (
        alt.Chart(agg)
        .mark_bar()
        .encode(
            y=alt.Y("feature:N", sort="-x", title="Feature"),
            x=alt.X("importance_mean:Q", title="Permutation RMSE increase (cycles)"),
            color=alt.Color("kind:N", title="Feature kind"),
            tooltip=[
                "feature:N",
                "kind:N",
                alt.Tooltip("importance_mean:Q", title="RMSE increase (cycles)", format=".3f"),
                alt.Tooltip("importance_std:Q", title="Seed SD (cycles)", format=".3f"),
            ],
        )
        .properties(title=f"{dataset} / {MODEL_LABELS.get(model, model)}: Top {top_n} features", height=360)
    )


def perm_importance_png(df: pd.DataFrame, dataset: str, model: str, top_n: int = 12) -> bytes:
    sub = df[(df["dataset"] == dataset) & (df["model"] == model)]
    agg = sub.groupby(["feature", "kind"], as_index=False).agg(
        importance_mean=("importance_mean", "mean"),
        importance_std=("importance_mean", "std"),
    ).fillna(0.0).sort_values("importance_mean", ascending=False).head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    color = MODEL_COLORS.get(model, "#0072B2")
    ax.barh(agg["feature"], agg["importance_mean"], xerr=agg["importance_std"],
            color=color, edgecolor="#0F172A", hatch=MODEL_HATCHES.get(model, ""), capsize=3)
    ax.set_xlabel("Permutation RMSE increase (cycles)", fontsize=12)
    ax.set_ylabel("Feature", fontsize=12)
    ax.set_title(f"{dataset} / {MODEL_LABELS.get(model, model)}: Top {top_n} attributed features", fontsize=13)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


def stability_heatmap_altair(df: pd.DataFrame, dataset: str, metric: str = "kendall_tau") -> alt.Chart:
    sub = df[(df["dataset"] == dataset) & (df["scope"] == "across_models")]
    rows = []
    for m in MODEL_ORDER:
        rows.append({"a": MODEL_LABELS[m], "b": MODEL_LABELS[m], "val": 1.0})
    for _, r in sub.iterrows():
        la = MODEL_LABELS.get(r["a"], r["a"])
        lb = MODEL_LABELS.get(r["b"], r["b"])
        rows.append({"a": la, "b": lb, "val": float(r[metric])})
        rows.append({"a": lb, "b": la, "val": float(r[metric])})
    hdf = pd.DataFrame(rows)
    order = [MODEL_LABELS[m] for m in MODEL_ORDER]
    heat = alt.Chart(hdf).mark_rect().encode(
        x=alt.X("a:N", title="Model", sort=order),
        y=alt.Y("b:N", title="Model", sort=order),
        color=alt.Color("val:Q", title=metric, scale=alt.Scale(scheme="blues", domain=[0, 1])),
        tooltip=["a:N", "b:N", alt.Tooltip("val:Q", format=".3f")],
    )
    text = alt.Chart(hdf).mark_text(baseline="middle", fontSize=13).encode(
        x=alt.X("a:N", sort=order),
        y=alt.Y("b:N", sort=order),
        text=alt.Text("val:Q", format=".2f"),
        color=alt.condition(alt.datum.val > 0.65, alt.value("white"), alt.value("#0F172A")),
    )
    return (heat + text).properties(title=f"{dataset}: Between-model rank stability ({metric})", height=320, width=380)


def stability_heatmap_png(df: pd.DataFrame, dataset: str, metric: str = "kendall_tau") -> bytes:
    sub = df[(df["dataset"] == dataset) & (df["scope"] == "across_models")]
    mat = np.eye(len(MODEL_ORDER))
    idx_map = {m: i for i, m in enumerate(MODEL_ORDER)}
    for _, r in sub.iterrows():
        if r["a"] in idx_map and r["b"] in idx_map:
            i, j = idx_map[r["a"]], idx_map[r["b"]]
            mat[i, j] = mat[j, i] = float(r[metric])
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=1)
    labels = [MODEL_LABELS[m] for m in MODEL_ORDER]
    ax.set_xticks(range(len(labels)), labels, fontsize=11)
    ax.set_yticks(range(len(labels)), labels, fontsize=11)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center",
                    color="white" if mat[i, j] > 0.65 else "#0F172A", fontsize=11)
    fig.colorbar(im, ax=ax, label=metric)
    ax.set_title(f"{dataset}: Between-model {metric}", fontsize=13)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 5: KB
def kb_chunks_per_doc_altair(chunks_per_doc: dict[str, int]) -> alt.Chart:
    df = pd.DataFrame([{"doc_id": k, "chunks": v} for k, v in chunks_per_doc.items()]).sort_values(
        "chunks", ascending=False
    )
    return (
        alt.Chart(df)
        .mark_bar(color="#0072B2")
        .encode(
            y=alt.Y("doc_id:N", sort="-x", title="Document ID"),
            x=alt.X("chunks:Q", title="Chunks (count)"),
            tooltip=["doc_id:N", "chunks:Q"],
        )
        .properties(title="Knowledge base chunks per document", height=360)
    )


def kb_chunks_per_doc_png(chunks_per_doc: dict[str, int]) -> bytes:
    df = pd.DataFrame([{"doc_id": k, "chunks": v} for k, v in chunks_per_doc.items()]).sort_values(
        "chunks", ascending=True
    )
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.barh(df["doc_id"], df["chunks"], color="#0072B2", edgecolor="#0F172A")
    ax.set_xlabel("Chunks (count)", fontsize=12)
    ax.set_ylabel("Document ID", fontsize=12)
    ax.set_title("Knowledge base chunks per document", fontsize=13)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 6: Engine comparison
def engine_model_comparison_altair(df: pd.DataFrame, dataset: str, unit_id: int) -> alt.Chart:
    d = df.copy()
    agg = d.groupby(["model", "model_label"], as_index=False).agg(
        rul_pred=("rul_pred", "mean"),
        rul_lo=("rul_lo", "mean"),
        rul_hi=("rul_hi", "mean"),
        true_rul_raw=("true_rul_raw", "first"),
    )
    base = alt.Chart(agg).encode(
        x=alt.X("model_label:N", title="Model", sort=[MODEL_LABELS[m] for m in MODEL_ORDER]),
        color=alt.Color("model_label:N", title="Model", scale=_model_color_scale()),
    )
    err = base.mark_errorbar(ticks=True, thickness=2).encode(
        y=alt.Y("rul_lo:Q", title="RUL (cycles)"),
        y2="rul_hi:Q",
    )
    pts = base.mark_point(filled=True, size=120).encode(
        y="rul_pred:Q",
        shape=alt.Shape("model_label:N", title="Model", scale=_model_shape_scale()),
        tooltip=[
            "model_label:N",
            alt.Tooltip("rul_pred:Q", title="Mean predicted RUL (cycles)", format=".1f"),
            alt.Tooltip("rul_lo:Q", title="90% interval low (cycles)", format=".1f"),
            alt.Tooltip("rul_hi:Q", title="90% interval high (cycles)", format=".1f"),
            alt.Tooltip("true_rul_raw:Q", title="Official true RUL (cycles)", format=".0f"),
        ],
    )
    true_val = float(agg["true_rul_raw"].iloc[0])
    rule = alt.Chart(pd.DataFrame({"y": [true_val]})).mark_rule(strokeDash=[6, 4], color="#0F172A").encode(
        y="y:Q"
    )
    return (err + pts + rule).properties(
        title=f"{dataset} test unit {unit_id}: Saved predictions (mean over seeds) & 90% intervals vs true RUL ({true_val:.0f})",
        height=320,
    )


def engine_model_comparison_png(df: pd.DataFrame, dataset: str, unit_id: int) -> bytes:
    agg = df.groupby(["model", "model_label"], as_index=False).agg(
        rul_pred=("rul_pred", "mean"),
        rul_lo=("rul_lo", "mean"),
        rul_hi=("rul_hi", "mean"),
        true_rul_raw=("true_rul_raw", "first"),
    ).set_index("model").reindex(MODEL_ORDER).reset_index()
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    x = np.arange(len(agg))
    for i, (m_val, y_val, lo_val, hi_val) in enumerate(
        zip(
            agg["model"].astype(str).tolist(),
            agg["rul_pred"].to_numpy(float),
            agg["rul_lo"].to_numpy(float),
            agg["rul_hi"].to_numpy(float),
            strict=True,
        )
    ):
        m = str(m_val)
        y = float(y_val)
        lo = float(lo_val)
        hi = float(hi_val)
        ax.errorbar(
            i, y, yerr=[[y - lo], [hi - y]], fmt=MODEL_MARKERS[m], color=MODEL_COLORS[m],
            markersize=9, capsize=6, elinewidth=2, label=MODEL_LABELS[m],
        )
    true_val = float(agg["true_rul_raw"].iloc[0])
    ax.axhline(true_val, color="#0F172A", linestyle="--", linewidth=1.5, label=f"Official true RUL ({true_val:.0f})")
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in agg["model"]], fontsize=12)
    ax.set_ylabel("RUL (cycles)", fontsize=12)
    ax.set_title(f"{dataset} test unit {unit_id}: Predictions & 90% conformal intervals", fontsize=13)
    ax.legend(fontsize=10, frameon=True)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 7: Relevance
def relevance_ci_altair(df: pd.DataFrame, metric: str, dataset: str) -> alt.Chart:
    d = _prep_model_col(df[(df["metric"] == metric) & (df["dataset"] == dataset)])
    base = alt.Chart(d).encode(
        x=alt.X("model_label:N", title="Model", sort=[MODEL_LABELS[m] for m in MODEL_ORDER]),
        color=alt.Color("model_label:N", title="Model", scale=_model_color_scale()),
    )
    bars = base.mark_bar(opacity=0.85).encode(
        y=alt.Y("mean:Q", title=metric.replace("_", " ")),
        tooltip=[
            "dataset:N",
            "model_label:N",
            alt.Tooltip("mean:Q", format=".3f"),
            alt.Tooltip("ci_low:Q", format=".3f"),
            alt.Tooltip("ci_high:Q", format=".3f"),
            "n_pairs:Q",
        ],
    )
    err = base.mark_errorbar().encode(y="ci_low:Q", y2="ci_high:Q")
    return (bars + err).properties(title=f"{dataset}: {metric} (95% bootstrap CI)", height=320)


def relevance_ci_png(df: pd.DataFrame, metric: str, dataset: str) -> bytes:
    d = df[(df["metric"] == metric) & (df["dataset"] == dataset)].set_index("model").reindex(MODEL_ORDER).reset_index()
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    x = np.arange(len(d))
    y = d["mean"].to_numpy(float)
    yerr = np.vstack([y - d["ci_low"].to_numpy(float), d["ci_high"].to_numpy(float) - y])
    bars = ax.bar(x, y, yerr=yerr, capsize=6, color=[MODEL_COLORS[m] for m in d["model"]], edgecolor="#0F172A")
    for bar, m in zip(bars, d["model"], strict=True):
        bar.set_hatch(MODEL_HATCHES[m])
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in d["model"]], fontsize=12)
    ax.set_ylabel(metric.replace("_", " "), fontsize=12)
    ax.set_title(f"{dataset}: {metric} (95% bootstrap CI)", fontsize=13)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    return fig_to_png_bytes(fig)


# ------------------------------------------------------------------ Page 8: Training curves
def training_curve_altair(df: pd.DataFrame, dataset: str, model: str, seed: int) -> alt.Chart:
    melted = df.melt(
        id_vars=["epoch"],
        value_vars=["train_loss", "val_loss"],
        var_name="split",
        value_name="loss",
    )
    return (
        alt.Chart(melted)
        .mark_line(point=True, strokeWidth=2)
        .encode(
            x=alt.X("epoch:Q", title="Epoch"),
            y=alt.Y("loss:Q", title="Loss (normalized target MSE)"),
            color=alt.Color("split:N", title="Split"),
            strokeDash=alt.StrokeDash("split:N", title="Split"),
            tooltip=["epoch:Q", "split:N", alt.Tooltip("loss:Q", format=".5f")],
        )
        .properties(title=f"{dataset} / {MODEL_LABELS.get(model, model)} / seed {seed}: Training vs validation loss", height=320)
    )


def training_curve_png(df: pd.DataFrame, dataset: str, model: str, seed: int) -> bytes:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    ax1.plot(df["epoch"], df["train_loss"], label="train_loss", color="#0072B2", linestyle="-", marker="o", markersize=4)
    ax1.plot(df["epoch"], df["val_loss"], label="val_loss", color="#D55E00", linestyle="--", marker="s", markersize=4)
    ax1.set_xlabel("Epoch", fontsize=11)
    ax1.set_ylabel("Loss (normalized target MSE)", fontsize=11)
    ax1.set_title("Loss curves", fontsize=12)
    ax1.legend(fontsize=10)
    ax1.grid(alpha=0.3)

    ax2.plot(df["epoch"], df["val_rmse_cycles"], label="val_rmse_cycles", color="#009E73", linestyle="-", marker="^", markersize=4)
    ax2.set_xlabel("Epoch", fontsize=11)
    ax2.set_ylabel("Validation RMSE (cycles)", fontsize=11)
    ax2.set_title("Validation RMSE (cycles)", fontsize=12)
    ax2.legend(fontsize=10)
    ax2.grid(alpha=0.3)

    fig.suptitle(f"{dataset} / {MODEL_LABELS.get(model, model)} / seed {seed}", fontsize=13)
    fig.tight_layout()
    return fig_to_png_bytes(fig)
