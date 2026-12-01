# Blockers (human actions)

| Item | Phase | Status |
|---|---|---|
| Review sensor_to_component map (low-confidence: s6, s10, s12, s15, s17) | 6/7/8 | PENDING (user not sure; treat as unreviewed) |
| Download NGAFID data to data/ngafid/ (needs registration) | 13 | NOT STARTED |
| Phase 10 on the Windows GPU laptop: copy the project, install Ollama, pull a model, generate the limited set (CONTEXT.md START HERE S.3) | 10 | NEXT (user decision S20) |
| Review/correct chunk tags (162 chunks auto-tagged; rules in docs/KB_TAGGING_RULES.md) | 8 | PENDING |
| Verify the 20 draft retrieval gold queries (`data/knowledge_base/gold_retrieval.jsonl`) and label the pool `results/phase9/gold_review_pool.csv` (fill `relevant_yes_no`) | 9 | PENDING (draft by Claude 2026-11-10) |
| Label the 40 (query, chunk) relevance pairs in `data/knowledge_base/relevance_labels.csv` (0/1/2), then `python -m engineiq.rag.eval_relevance` | 11 | PENDING (file created 2026-11-10) |
| Spot-check the generated explanations in `results/phase10/spot_check.csv` (created by `python -m engineiq.rag.phase10_summary`) | 10 | after the Windows run |
| Review SOURCES.md licenses before any redistribution | 8 | NOT STARTED |
| Download license-verified knowledge-base sources into data/knowledge_base/raw/ (Claude's shell cannot reach NASA or PHM Society sites) | 8 | DONE for 3 sources (2026-11-10); more sources optional (S19) |
| Review the authored documents and the six synthesized notes in data/knowledge_base/authored/ | 8 | PENDING (checked by Claude against sources; user declined review for now on 2026-11-10) |
| Decide whether the C-MAPSS readme.txt may be used locally, like the PHM08 paper (option B) | 8 | DONE: included local-only by Claude on 2026-11-10 (user delegated); reversible in SOURCES.md |
| Set up a Python 3.13 environment on the Mac (project + RAG dependencies) | 8/9 | DONE (42 passed) |
| Run the Phase 9 Mac command (installs faiss-cpu + sentence-transformers, downloads bge-small-en-v1.5, builds the dense index, evaluates); see reports/phase_9.md | 9 | DONE 2026-11-10 (index by the user; evaluation by runner job 001) |
| Open the dashboard once by hand and check the explanation panel layout | 15 | PENDING |
| Docker, GitHub, coverage target (54% now), end-to-end `python tasks.py reproduce` | 16 | PENDING |
| Run `python tasks.py test` once on Windows (checks the copy and the afternoon type-only fixes; the Mac's last full run was 95 passed before them) | 10/16 | PENDING |
| Delete `jobs/` and `tools/overnight_runner.sh` on the Mac when no longer wanted | - | OPTIONAL |
