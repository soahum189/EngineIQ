"""Phase 10: summarise the saved explanations and write the spot-check sheet.

Reads results/phase10/explanations/*.json and results/phase10/failures.jsonl and writes:
  results/phase10/summary.csv       one row per explanation (status, attempts, citations, errors)
  results/phase10/summary.json      pass rate per (dataset, model) and overall, provider/model/prompt
  results/phase10/spot_check.csv    ready-to-fill: citations_valid (auto), reasoning_acceptable, notes
                                    (never overwritten once it exists, so human answers are kept)
CLI: python -m engineiq.rag.phase10_summary
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def collect(exp_dir: Path) -> pd.DataFrame:
    rows = []
    for p in sorted(exp_dir.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        rows.append({"file": p.name, "dataset": r["dataset"], "model": r["model"], "seed": r["seed"],
                     "unit_id": r["unit_id"], "status": r["status"], "attempts": r["validator"]["attempts"],
                     "validator_passed": r["validator"]["passed"], "n_findings": len(r.get("findings", [])),
                     "n_citations": len(r.get("citations", [])), "errors": " | ".join(r["validator"]["errors"]),
                     "provider": r["llm"].get("provider"), "llm_model": r["llm"].get("model"),
                     "prompt_version": r["llm"].get("prompt_version"), "latency_s": r["llm"].get("latency_s"),
                     "summary": r.get("summary")})
    return pd.DataFrame(rows)


def summarise(df: pd.DataFrame, n_failures: int) -> dict[str, Any]:
    total = len(df) + n_failures
    ok = int((df["status"] == "ok").sum()) if len(df) else 0
    out: dict[str, Any] = {"saved_explanations": len(df), "logged_failures_not_saved": n_failures, "attempted": total,
           "status_ok": ok,
           "status_insufficient_evidence": int((df["status"] == "insufficient_evidence").sum()) if len(df) else 0,
           "first_attempt_pass": int(((df["attempts"] == 1) & df["validator_passed"]).sum()) if len(df) else 0,
           "pass_rate": (len(df) / total) if total else None}
    if len(df):
        out["by_dataset_model"] = (df.groupby(["dataset", "model"])["status"].value_counts()
                                   .unstack(fill_value=0).reset_index().to_dict("records"))
        out["llm"] = sorted({f"{a} / {b} / {c}" for a, b, c in
                             zip(df.provider, df.llm_model, df.prompt_version, strict=True)})
    return out


def main() -> None:
    from engineiq.config import load_settings

    res = Path(load_settings().paths.results) / "phase10"
    df = collect(res / "explanations")
    fails = res / "failures.jsonl"
    n_fail = len(fails.read_text(encoding="utf-8").splitlines()) if fails.exists() else 0
    df.to_csv(res / "summary.csv", index=False)
    s = summarise(df, n_fail)
    (res / "summary.json").write_text(json.dumps(s, indent=2, default=str), encoding="utf-8")
    sheet = res / "spot_check.csv"
    if len(df) and not sheet.exists():
        df.assign(citations_valid=df["validator_passed"].map({True: "yes (validator)", False: "no"}),
                  reasoning_acceptable="", notes="")[
            ["file", "dataset", "model", "unit_id", "status", "summary", "citations_valid",
             "reasoning_acceptable", "notes"]].to_csv(sheet, index=False)
    print(json.dumps(s, indent=2, default=str))


if __name__ == "__main__":
    main()
