"""Train everything: 4 models x 2 datasets x 5 seeds. Resumable.

Usage:
  python -m engineiq.training.run_all --list
  python -m engineiq.training.run_all --seeds 42
  python -m engineiq.training.run_all
"""
from __future__ import annotations

import argparse
import time
import traceback
from pathlib import Path

from engineiq.config import load_settings
from engineiq.models.factory import NEURAL_MODELS
from engineiq.training.run_experiment import run as run_neural
from engineiq.training.run_gbm import run as run_gbm
from engineiq.training.trainer import CollapseError

ALL_MODELS = ["lightgbm", *NEURAL_MODELS]  # fast model first


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", help="default: all training seeds")
    ap.add_argument("--models", nargs="*", choices=ALL_MODELS)
    ap.add_argument("--datasets", nargs="*", choices=["FD001", "FD003"])
    ap.add_argument("--list", action="store_true", help="show done/pending and exit")
    a = ap.parse_args()

    cfg = load_settings()
    seeds = a.seeds or cfg.training_seeds
    models = a.models or ALL_MODELS
    datasets = a.datasets or cfg.data.subsets
    fail_log = Path(cfg.paths.results) / "phase4" / "FAILURES.txt"
    fail_log.parent.mkdir(parents=True, exist_ok=True)

    # seed is the OUTER loop so an interrupted batch still has complete seed sets
    jobs = [(s, d, m) for s in seeds for d in datasets for m in models]

    def done(s: int, d: str, m: str) -> bool:
        return (Path(cfg.paths.models) / d / m / str(s) / "metadata.json").exists()

    if a.list:
        for s, d, m in jobs:
            print(f"{'DONE   ' if done(s, d, m) else 'PENDING'} {d} {m} seed={s}")
        n_done = sum(done(*j) for j in jobs)
        print(f"\n{n_done}/{len(jobs)} done")
        return

    t0 = time.time()
    ok = skipped = failed = 0
    for i, (s, d, m) in enumerate(jobs, 1):
        print(f"\n===== [{i}/{len(jobs)}] {d} {m} seed={s} =====", flush=True)
        if done(s, d, m):
            skipped += 1
            print("already done, skipping")
            continue
        try:
            if m == "lightgbm":
                run_gbm(d, s)
            else:
                run_neural(d, m, s)
            ok += 1
        except CollapseError as e:
            failed += 1
            msg = f"COLLAPSE {d} {m} seed={s}: {e}"
            print(msg)
            with open(fail_log, "a") as f:
                f.write(msg + "\n")
        except Exception:
            failed += 1
            msg = f"ERROR {d} {m} seed={s}:\n{traceback.format_exc()}"
            print(msg)
            with open(fail_log, "a") as f:
                f.write(msg + "\n")

    mins = (time.time() - t0) / 60
    print(f"\nFINISHED in {mins:.1f} min | trained={ok} skipped={skipped} failed={failed}")
    if failed:
        print(f"See {fail_log}. Do NOT use results until failures are understood.")


if __name__ == "__main__":
    main()