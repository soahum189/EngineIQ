"""Phase 10: explanation generation (retrieve -> prompt -> LLM -> validate).

``explain(payload, ...)`` takes a /v1/predict response (as a dict) and returns the
explanation record planned for /v1/explain (CONTEXT.md 8.8):

  status: "ok" | "insufficient_evidence" | "unavailable"
  summary, findings[{claim, citations}], caveats[]
  citations[{chunk_id, doc_id, title, page, license, source_url}]   (cited chunks only)
  retrieved[{chunk_id, score, dense_rank, bm25_rank}], queries[]
  validator {passed, errors[], attempts}
  llm {provider, model, prompt_version, temperature, max_tokens, latency_s, generated_at, from_cache}
  disclaimer                                                          (R7: always added here)

Failure policy: one regeneration with the validator errors shown to the model;
if it still fails, status "unavailable", no explanation text is returned, and the
attempt is logged to results/phase10/failures.jsonl. An unvalidated explanation
is never returned.

CLI (runs on the Mac, where the models are):
  python -m engineiq.rag.generate --dataset FD003 --model gru --units 54 [--provider ollama]
"""
from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from engineiq.rag.llm import LLMClient, LLMError
from engineiq.rag.prompts import Prompt, load_prompt, render_user
from engineiq.rag.query_builder import (
    PredictionContext,
    SensorInfo,
    build_queries,
    load_sensor_info,
)
from engineiq.rag.retrieve import Retriever
from engineiq.rag.validate import validate

DISCLAIMER = ("Research prototype on simulated NASA C-MAPSS data. The explanation is generated "
              "by a language model from the cited passages and checked only for citation and "
              "number consistency, not for correct reasoning. Not for maintenance decisions.")
RETRY_NOTE = ("Your previous answer failed these checks:\n{errors}\n"
              "Write the JSON object again and fix every listed problem.")


def explain(payload: dict, retriever: Retriever, client: LLMClient, prompt: Prompt,
            sensors: dict[str, SensorInfo], top_k: int = 5, mode: str = "rrf",
            temperature: float = 0.0, max_tokens: int = 400,
            failure_log: str | Path | None = None) -> dict:
    ctx = PredictionContext(payload["dataset"], float(payload["rul_pred"]), payload["health_state"],
                            [(s["feature"], float(s["delta_cycles"])) for s in payload["top_sensors"]])
    queries = build_queries(ctx, sensors)
    hits = retriever.retrieve(queries.all, top_k, mode)
    evidence = [h.chunk for h in hits]
    retrieved = {h.chunk_id: h.chunk.text for h in hits}
    user = render_user(prompt, payload, evidence, sensors)
    known = set(retriever.by_id)

    attempts, errors, result, llm_meta = 0, [], None, {}
    message = user
    for attempts in (1, 2):
        try:
            out = client.generate(prompt.system, message, max_tokens, temperature)
        except LLMError as e:
            errors = [f"LLM error: {e}"]
            break
        llm_meta = {"provider": out.provider, "model": out.model, "latency_s": round(out.latency_s, 3),
                    "prompt_tokens": out.prompt_tokens, "completion_tokens": out.completion_tokens}
        result = validate(out.text, payload, retrieved, known, sensors)
        errors = result.errors
        if result.passed:
            break
        message = user + "\n\n" + RETRY_NOTE.format(errors="\n".join(f"- {e}" for e in errors))

    record: dict = {
        "dataset": payload["dataset"], "model": payload.get("model"), "seed": payload.get("seed"),
        "unit_id": payload.get("unit_id"), "rul_pred": payload["rul_pred"],
        "rul_lo": payload.get("rul_lo"), "rul_hi": payload.get("rul_hi"),
        "health_state": payload["health_state"], "top_sensors": payload["top_sensors"],
        "queries": queries.all,
        "retrieved": [{"chunk_id": h.chunk_id, "score": round(h.score, 6), "dense_rank": h.dense_rank,
                       "bm25_rank": h.bm25_rank} for h in hits],
        "validator": {"passed": bool(result and result.passed), "errors": errors, "attempts": attempts},
        "llm": {"provider": getattr(client, "provider", "unknown"), "model": getattr(client, "model", ""),
                **llm_meta, "prompt_version": prompt.version, "temperature": temperature,
                "max_tokens": max_tokens, "retrieval_mode": mode,
                "generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "from_cache": False},
        "disclaimer": DISCLAIMER,
    }
    if result and result.passed and result.explanation:
        exp = result.explanation
        cited = list(dict.fromkeys(c for f in exp.findings for c in f.citations))
        record.update({
            "status": "insufficient_evidence" if exp.insufficient_evidence else "ok",
            "summary": exp.summary,
            "findings": [f.model_dump() for f in exp.findings],
            "caveats": exp.caveats,
            "citations": [{"chunk_id": c, "doc_id": retriever.by_id[c].doc_id,
                           "title": retriever.by_id[c].title, "page": retriever.by_id[c].page,
                           "license": retriever.by_id[c].license,
                           "source_url": retriever.by_id[c].source_url} for c in cited],
        })
    else:
        record.update({"status": "unavailable", "summary": None, "findings": [], "caveats": [],
                       "citations": []})
        if failure_log is not None:
            Path(failure_log).parent.mkdir(parents=True, exist_ok=True)
            with open(failure_log, "a", encoding="utf-8") as f:
                f.write(json.dumps({k: record[k] for k in ("dataset", "model", "seed", "unit_id",
                                                          "validator", "llm")}) + "\n")
    return record


def explanation_path(results_dir: str | Path, rec: dict) -> Path:
    return (Path(results_dir) / "phase10" / "explanations" /
            f"{rec['dataset']}_{rec['model']}_{rec['seed']}_{rec['unit_id']}.json")


def save(results_dir: str | Path, rec: dict) -> Path:
    p = explanation_path(results_dir, rec)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return p


def main() -> None:
    from engineiq.config import load_settings
    from engineiq.rag.llm import make_client
    from engineiq.rag.retrieve import load_retriever
    from engineiq.service.app import PredictRequest, predict  # needs torch and the trained models

    ap = argparse.ArgumentParser(description="Generate validated explanations for test engines.")
    ap.add_argument("--dataset", required=True, choices=["FD001", "FD003"])
    ap.add_argument("--model", default="gru", choices=["lstm", "gru", "cnn_lstm", "lightgbm"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--units", type=int, nargs="+", required=True)
    ap.add_argument("--provider", choices=["replay", "ollama", "openai_compatible"])
    ap.add_argument("--embedder", choices=["model", "none"], default="model")
    args = ap.parse_args()
    cfg = load_settings()
    rag = cfg.rag
    llm_cfg = rag.get("llm", {})
    kind = None if args.embedder == "none" else "model"
    retriever = load_retriever(rag, kind)
    client = make_client(llm_cfg, args.provider)
    prompt = load_prompt(llm_cfg.get("prompt_file", "prompts/explain_v1.txt"))
    sensors = load_sensor_info(Path(rag["kb_dir"]) / "authored" / "sensor_reference.md")
    fail_log = Path(cfg.paths.results) / "phase10" / "failures.jsonl"
    for unit in args.units:
        payload = predict(PredictRequest(dataset=args.dataset, model=args.model, unit_id=unit,
                                         seed=args.seed)).model_dump()
        payload.pop("official_true_rul", None)  # ground truth never goes to the LLM
        rec = explain(payload, retriever, client, prompt, sensors, int(rag["retrieval"]["top_k"]),
                      "rrf" if kind else "bm25", float(llm_cfg.get("temperature", 0.0)),
                      int(llm_cfg.get("max_tokens", 400)), fail_log)
        print(f"{args.dataset} unit {unit}: {rec['status']} (attempts {rec['validator']['attempts']}) "
              f"-> {save(cfg.paths.results, rec)}")


if __name__ == "__main__":
    main()
