"""Cross-platform task runner (Makefile substitute; works the same on macOS and Windows).

Usage:  python tasks.py <task> [<task> ...]      e.g. python tasks.py test results
        python tasks.py --list

Every Python step runs in its OWN process: PyTorch, LightGBM and FAISS each load
their own OpenMP runtime and can crash when combined in one process (seen on
macOS, 2026-11-10).
"""
from __future__ import annotations

import shutil
import subprocess
import sys

PY = sys.executable
M = [PY, "-m"]

TASKS: dict[str, tuple[str, list[list[str]]]] = {
    "test": ("run the unit tests", [M + ["pytest", "-q"]]),
    "lint": ("ruff on the code", [M + ["ruff", "check", "src", "tests"]]),
    "typecheck": ("mypy on the package", [M + ["mypy", "src/engineiq", "--ignore-missing-imports"]]),
    "coverage": ("tests with coverage", [M + ["pytest", "-q", "--cov=src/engineiq", "--cov-report=term"]]),
    "serve": ("start the API on port 8000", [M + ["uvicorn", "engineiq.service.app:app", "--port", "8000"]]),
    "dashboard": ("start the Streamlit dashboard (start `serve` first, in another terminal)",
                  [M + ["streamlit", "run", "src/engineiq/dashboard/app.py"]]),
    "ui": ("alias for dashboard: start the Streamlit UI",
           [M + ["streamlit", "run", "src/engineiq/dashboard/app.py"]]),
    "ui-check": ("verify every data file and figure used by the UI",
                 [M + ["engineiq.dashboard.ui_check"]]),
    # ---- pipeline, in order
    "data": ("Phase 1: verify raw files and checksums", [M + ["engineiq.data.loader"]]),
    "train": ("Phase 4: train the neural models (5 seeds) and LightGBM",
              [M + ["engineiq.training.run_all"], M + ["engineiq.training.run_gbm"]]),
    "accuracy": ("Phase 5: accuracy tables and figures",
                 [M + ["engineiq.evaluation.accuracy"], M + ["engineiq.evaluation.plots_accuracy"]]),
    "uncertainty": ("Phase 6: intervals and conformal widening",
                    [M + ["engineiq.evaluation.run_uncertainty"], M + ["engineiq.evaluation.conformal"]]),
    "attribution": ("Phase 7: permutation importance, occlusion, component roll-up",
                    [M + ["engineiq.evaluation.run_attribution"], M + ["engineiq.evaluation.rollup"]]),
    "kb": ("Phase 8: knowledge base and sensor trends",
           [M + ["engineiq.rag.build_kb"], M + ["engineiq.rag.sensor_trends"]]),
    "retrieval": ("Phase 9: dense index, retrieval evaluation, example retrievals",
                  [M + ["engineiq.rag.index"], M + ["engineiq.rag.eval_retrieval"],
                   M + ["engineiq.rag.example_retrievals"]]),
    "axis3": ("Phase 11: occlusion for all models (one process each), retrieval, label scoring",
              [M + ["engineiq.rag.axis3", "occlusion", "--models", m] for m in ("lstm", "gru", "cnn_lstm",
                                                                                  "lightgbm")]
              + [M + ["engineiq.rag.axis3", "retrieve"], M + ["engineiq.rag.eval_relevance"]]),
    "results": ("Phase 12: three-axis table and RESULTS.md", [M + ["engineiq.evaluation.three_axis"]]),
    "ui2": ("Serve FastAPI v0.4.0 API + built React SPA at http://127.0.0.1:8000/app",
            [M + ["uvicorn", "engineiq.service.app:app", "--host", "127.0.0.1", "--port", "8000"]]),
    "ui2-dev": ("Start Vite development server for frontend/ at http://127.0.0.1:5173",
                [[shutil.which("npm") or "npm", "--prefix", "frontend", "run", "dev"]]),
}
TASKS["reproduce"] = ("raw data -> RESULTS.md (long; NOT yet run end to end, see CONTEXT.md)",
                      [c for t in ("data", "train", "accuracy", "uncertainty", "attribution", "kb", "retrieval",
                                   "axis3", "results") for c in TASKS[t][1]])


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "--list"):
        for name, (desc, _) in TASKS.items():
            print(f"{name:12s} {desc}")
        return 0
    for name in argv:
        if name not in TASKS:
            print(f"unknown task: {name} (python tasks.py --list)")
            return 2
        for cmd in TASKS[name][1]:
            print("$", " ".join(cmd[1:] if cmd[0] == PY else cmd), flush=True)
            rc = subprocess.call(cmd)
            if rc != 0:
                print(f"task {name} failed with exit code {rc}")
                return rc
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
