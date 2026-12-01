"""Phase 7 runner: python -m engineiq.evaluation.run_attribution [--smoke]"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from scipy.stats import kendalltau

from engineiq.config import load_settings
from engineiq.data.prepare import prepare_dataset
from engineiq.evaluation.attribution import occlusion, permutation_importance
from engineiq.models.factory import NEURAL_MODELS, build_model
from engineiq.models.gbm import engineer_features

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]


def _models_dir(cfg) -> Path:
    p = cfg.paths
    return Path(p["models"] if isinstance(p, dict) else p.models)


def _neural_predictor(cfg, ds: str, name: str, seed: int, n_features: int):
    path = _models_dir(cfg) / ds / name / str(seed) / "model.pt"
    obj = torch.load(path, map_location="cpu", weights_only=False)
    if isinstance(obj, torch.nn.Module):
        model = obj
    else:
        state = obj
        if isinstance(obj, dict):
            state = obj.get("state_dict", obj.get("model_state_dict", obj))
        model = build_model(name, n_features, cfg.models)
        model.load_state_dict(state)
    model.eval()
    cap = float(cfg.data.rul_cap)

    def predict(X: np.ndarray) -> np.ndarray:
        out = []
        with torch.no_grad():
            for i in range(0, len(X), 2048):
                xb = torch.as_tensor(X[i : i + 2048], dtype=torch.float32)
                out.append(model(xb).reshape(-1).numpy())
        return np.concatenate(out) * cap  # targets were trained as RUL / cap

    return predict


def _gbm_predictor(cfg, ds: str, seed: int):
    path = _models_dir(cfg) / ds / "lightgbm" / str(seed) / "model.joblib"
    point = joblib.load(path)["point"]
    # permutation happens on the raw window, THEN features are engineered
    return lambda X: np.asarray(point.predict(engineer_features(X))).reshape(-1)


def _predictor(cfg, ds, name, seed, n_features):
    if name == "lightgbm":
        return _gbm_predictor(cfg, ds, seed)
    return _neural_predictor(cfg, ds, name, seed, n_features)


def _kind(feat: str) -> str:
    return "operating_setting" if feat.startswith("op") else "sensor"


def _stability(df: pd.DataFrame, out_dir: Path) -> None:
    rows, flags = [], {}
    for ds, dds in df.groupby("dataset"):
        # across seeds, per model
        for model, dm in dds.groupby("model"):
            piv = dm.pivot(index="feature", columns="seed", values="importance_mean")
            for a, b in itertools.combinations(piv.columns, 2):
                tau = kendalltau(piv[a], piv[b])[0]
                ov = len(set(piv[a].nlargest(5).index) & set(piv[b].nlargest(5).index)) / 5
                rows.append(dict(dataset=ds, scope="across_seeds", a=f"{model}:{a}",
                                 b=f"{model}:{b}", kendall_tau=tau, top5_overlap=ov))
        # across models, using seed-mean importance
        mean_imp = dds.groupby(["model", "feature"])["importance_mean"].mean().unstack(0)
        for a, b in itertools.combinations(mean_imp.columns, 2):
            tau = kendalltau(mean_imp[a], mean_imp[b])[0]
            ov = len(set(mean_imp[a].nlargest(5).index) & set(mean_imp[b].nlargest(5).index)) / 5
            rows.append(dict(dataset=ds, scope="across_models", a=a, b=b,
                             kendall_tau=tau, top5_overlap=ov))
        orders = {m: tuple(mean_imp[m].sort_values(ascending=False).index) for m in mean_imp}
        flags[ds] = {"identical_ranking_all_models": len(set(orders.values())) == 1,
                     "rankings": {m: list(o) for m, o in orders.items()}}
    pd.DataFrame(rows).to_csv(out_dir / "stability.csv", index=False)
    (out_dir / "stability_flags.json").write_text(json.dumps(flags, indent=2))
    for ds, fl in flags.items():
        if fl["identical_ranking_all_models"]:
            print(f"[FLAG] {ds}: all models give an identical ranking, review manually.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+", default=None)
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--seeds", nargs="+", type=int, default=None)
    ap.add_argument("--repeats", type=int, default=None)
    ap.add_argument("--smoke", action="store_true", help="1 dataset, 1 model, 1 seed, 2 repeats")
    args = ap.parse_args()

    cfg = load_settings()
    datasets = args.datasets or list(cfg.data.subsets)
    seeds = args.seeds or list(cfg.training_seeds)
    repeats = args.repeats or int(cfg.attribution["perm_repeats"])
    top_k = int(cfg.attribution["top_k"])
    models = args.models
    out_dir = Path(cfg.paths["results"] if isinstance(cfg.paths, dict) else cfg.paths.results)
    out_dir = out_dir / ("phase7_smoke" if args.smoke else "phase7")
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.smoke:
        datasets, models, seeds, repeats = datasets[:1], ["gru"], seeds[:1], 2

    imp_rows, local_rows = [], []
    for ds in datasets:
        prep = prepare_dataset(ds, cfg, save=False)
        feats = list(prep.features)
        train_mean = prep.X_train.mean(axis=(0, 1))  # scaled-space training mean per feature
        # local examples: lowest, mid-life (closest to 60) and highest true-RUL test engines
        y_raw = np.asarray(prep.y_test_raw)
        picks = {"lowest_rul": int(np.argmin(y_raw)),
                 "mid_life": int(np.argmin(np.abs(y_raw - 60))),
                 "highest_rul": int(np.argmax(y_raw))}
        for name in models:
            for seed in seeds:
                predict = _predictor(cfg, ds, name, seed, len(feats))
                base, mean, std = permutation_importance(
                    predict, prep.X_val, prep.y_val, repeats=repeats, seed=cfg.seed)
                for j, f in enumerate(feats):
                    imp_rows.append(dict(dataset=ds, model=name, seed=seed, feature=f,
                                         kind=_kind(f), baseline_rmse=base,
                                         importance_mean=mean[j], importance_std=std[j]))
                if seed == seeds[0]:
                    for tag, idx in picks.items():
                        pred, delta, _ = occlusion(predict, prep.X_test[idx], train_mean,
                                                   feats, top_k)
                        order = np.argsort(-np.abs(delta))
                        for rank, j in enumerate(order, 1):
                            local_rows.append(dict(
                                dataset=ds, model=name, seed=seed, example=tag,
                                test_unit=int(prep.test_units[idx]),
                                true_rul=float(y_raw[idx]), pred_rul=pred, rank=rank,
                                feature=feats[j], kind=_kind(feats[j]),
                                delta_cycles=float(delta[j]), in_top_k=rank <= top_k))
                print(f"done {ds} {name} seed={seed} baseline_rmse={base:.2f}", flush=True)

    df = pd.DataFrame(imp_rows)
    df.to_csv(out_dir / "permutation_importance.csv", index=False)
    pd.DataFrame(local_rows).to_csv(out_dir / "local_examples.csv", index=False)
    if not args.smoke:
        _stability(df, out_dir)
    print(f"wrote {out_dir}")


if __name__ == "__main__":
    main()