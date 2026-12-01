"""Build every LaTeX table of the paper directly from the staged results CSVs."""
import pandas as pd, numpy as np
from decimal import Decimal, ROUND_HALF_UP


def f(x, d=2):
    """Round half-up after trimming float noise, so every machine prints the same digits."""
    q = Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"{q:.{d}f}"
R = "results/"  # run from the project root
NAME = {"lstm": "LSTM", "gru": "GRU", "cnn_lstm": "CNN-LSTM", "lightgbm": "LightGBM"}
ORDER = ["cnn_lstm", "gru", "lightgbm", "lstm"]
DS = ["FD001", "FD003"]

def m(x, d=2):  # number with a proper minus sign
    s = f(x, d)
    return s.replace("-", "$-$") if s.startswith("-") else s

def acc_table():
    a = pd.read_csv(R + "phase5/accuracy_table.csv")
    rows = []
    for ds in DS:
        for i, mod in enumerate(ORDER):
            g = a[(a.dataset == ds) & (a.model == mod)].set_index("split")
            v, t, c = g.loc["val"], g.loc["test_raw"], g.loc["test_capped"]
            sd = lambda r: "" if mod == "lightgbm" else f"$\\pm${f(r.rmse_std, 2)}"
            first = f"\\multirow{{4}}{{*}}{{{ds}}}" if i == 0 else ""
            rows.append(f"{first} & {NAME[mod]} & {f(v.rmse_mean, 2)}{sd(v)} & {f(t.rmse_mean, 2)}{sd(t)} & "
                        f"[{f(t.rmse_ci_lo, 2)}, {f(t.rmse_ci_hi, 2)}] & {f(c.rmse_mean, 2)}{sd(c)} & "
                        f"[{f(c.rmse_ci_lo, 2)}, {f(c.rmse_ci_hi, 2)}] & {f(t.nasa_mean, 1)} \\\\")
        if ds == "FD001":
            rows.append("\\midrule")
    return "\n".join(rows)

def pair_table():
    p = pd.read_csv(R + "phase5/pairwise_tests.csv")
    p = p[p.split == "test_raw"]
    pairs = [("lstm", "gru"), ("lstm", "cnn_lstm"), ("lstm", "lightgbm"),
             ("gru", "cnn_lstm"), ("gru", "lightgbm"), ("cnn_lstm", "lightgbm")]
    rows = []
    for a_, b_ in pairs:
        cells = []
        for ds in DS:
            r = p[(p.dataset == ds) & (p.model_a == a_) & (p.model_b == b_)].iloc[0]
            cells.append(f"{m(r.mean_diff_a_minus_b)} [{m(r.ci_lo)}, {m(r.ci_hi)}]")
        rows.append(f"{NAME[a_]} -- {NAME[b_]} & {cells[0]} & {cells[1]} \\\\")
    return "\n".join(rows)

def ours_rows():
    a = pd.read_csv(R + "phase5/accuracy_table.csv")
    rows = []
    for i, mod in enumerate(["lstm", "gru", "cnn_lstm", "lightgbm"]):
        cells = []
        for ds in DS:
            g = a[(a.dataset == ds) & (a.model == mod)].set_index("split")
            cells.append(f"{f(g.loc['test_raw'].rmse_mean, 2)} ({f(g.loc['test_capped'].rmse_mean, 2)})")
        note = "\\multirow{4}{*}{\\shortstack[l]{cap 125, 5 seeds,\\\\shared recipe}}" if i == 0 else ""
        rows.append(f"Ours, {NAME[mod]} & {cells[0]} & {cells[1]} & {note} \\\\")
    return "\n".join(rows)

def raw_bucket_table():
    b = pd.read_csv(R + "paper/raw_coverage_by_bucket.csv")
    rows = []
    for mod in ["lstm", "gru", "cnn_lstm", "lightgbm"]:
        cells = []
        for ds in DS:
            for bk in ["<30", "30-100", ">=100"]:
                cells.append(f"{f(b[(b.dataset == ds) & (b.model == mod) & (b.bucket == bk)].raw_coverage.iloc[0], 2)}")
        rows.append(f"{NAME[mod]} & " + " & ".join(cells) + " \\\\")
    return "\n".join(rows)

def cov_table():
    u = pd.read_csv(R + "phase6/uncertainty_table.csv"); u = u[u.level == 0.9]
    ac = pd.read_csv(R + "paper/test_coverage_above_cap.csv")
    rows = []
    for ds in DS:
        for i, mod in enumerate(ORDER):
            g = u[(u.dataset == ds) & (u.model == mod)].set_index("split")
            above = ac[(ac.dataset == ds) & (ac.model == mod)].after_coverage_above_cap.iloc[0]
            first = f"\\multirow{{4}}{{*}}{{{ds}}}" if i == 0 else ""
            rows.append(f"{first} & {NAME[mod]} & {f(g.loc['val_heldout'].q_cycles, 1)} & "
                        f"{f(g.loc['val_heldout'].after_picp, 3)} & {f(g.loc['test_raw'].after_picp, 3)} & "
                        f"{f(g.loc['test_capped'].after_picp, 3)} & {f(above, 2)} \\\\")
        if ds == "FD001":
            rows.append("\\midrule")
    return "\n".join(rows)

def stab_table():
    s = pd.read_csv(R + "phase7/stability.csv")
    a = s[s.scope == "across_seeds"].copy(); a["model"] = a.a.str.split(":").str[0]
    am = a.groupby(["dataset", "model"])[["kendall_tau", "top5_overlap"]].mean()
    x = s[s.scope == "across_models"]
    def tau(ds, m1, m2):
        r = x[(x.dataset == ds) & (((x.a == m1) & (x.b == m2)) | ((x.a == m2) & (x.b == m1)))]
        return r.kendall_tau.iloc[0]
    neural = ["lstm", "gru", "cnn_lstm"]
    def rng_(vals): return f"{f(min(vals), 2)}--{f(max(vals), 2)}"
    rows = []
    rows.append("GRU vs.\\ LSTM & " + " & ".join(f"{f(tau(ds, 'gru', 'lstm'), 2)}" for ds in DS) + " \\\\")
    rows.append("Neural vs.\\ neural & " + " & ".join(rng_([tau(ds, a_, b_) for a_, b_ in [('lstm','gru'),('lstm','cnn_lstm'),('gru','cnn_lstm')]]) for ds in DS) + " \\\\")
    rows.append("LightGBM vs.\\ neural & " + " & ".join(rng_([tau(ds, 'lightgbm', n) for n in neural]) for ds in DS) + " \\\\")
    for mod in neural:
        rows.append(f"Across seeds, {NAME[mod]} & " + " & ".join(
            f"{f(am.loc[(ds, mod)].kendall_tau, 3)} / {f(am.loc[(ds, mod)].top5_overlap, 2)}" for ds in DS) + " \\\\")
    return "\n".join(rows)

T = {"ACC": acc_table(), "PAIRS": pair_table(), "OURS": ours_rows(), "RAWB": raw_bucket_table(),
     "COV": cov_table(), "STAB": stab_table()}
if __name__ == "__main__":
    for k, v in T.items():
        print("%%", k); print(v)
