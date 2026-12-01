# EngineIQ limitations

EngineIQ is a research prototype. **It is not certified for aviation maintenance decisions.**

## Data and labels
1. C-MAPSS is a physics-based simulation, not real flight data. Known gaps to real engines: cruise snapshots only, fault onset unrelated to operating history, faults limited to flow/efficiency changes, maintenance folded into noise (see `data/knowledge_base/authored/note_simulation_limits.md`).
2. RUL labels are capped at 125 cycles. Models cannot predict above 125, while official test RULs reach 145, so the highest-RUL test engines are always under-predicted.
3. The cap puts about 30% of training windows at the label ceiling; this broke naive LightGBM upper-quantile heads (fixed with `boost_from_average=False`).
4. FD003 has two fault modes (HPC, fan) but no per-engine fault labels. EngineIQ never states which fault an engine has. The 56/44 split of FD003 training engines by sensor direction is an inference, not ground truth.

## Models and uncertainty
5. Accuracy differences between the four models are small relative to seed variance: 0 of 24 test-set model pairs are distinguishable (`RESULTS.md`).
6. Mid-life engines (true RUL 30-100) are over-predicted most.
7. The raw-label test coverage shortfall of the calibrated 90% intervals is largely a label-ceiling artifact (engines with true RUL above 125).
8. LightGBM training is deterministic: its five "seeds" give identical results.
9. The service uses the seed-42 model only, with one constant conformal widening per (dataset, model, seed), fitted on all validation engines.
10. Occlusion and permutation importance describe what a model relied on, not physical causes.

## Retrieval and explanations
11. The knowledge base is small (13 documents, 162 chunks) and curated; retrieval quality does not generalise beyond it. Two sources (the PHM08 paper and the dataset readme) are local-use only because their redistribution terms are unverified.
12. The retrieval gold set (20 queries) and relevance labels have a single annotator and a small n; retrieval and Axis 3 conclusions carry wide uncertainty. On the draft gold set BM25, dense and RRF retrieval are statistically indistinguishable.
13. Axis 3's automatic proxy depends on author-defined sensor-to-component tags; the same map tags chunks and queries' sensors, so the proxy is circular and is used as secondary evidence only. The map itself has not been reviewed by a domain expert.
14. LLM output can be wrong even with citations. The validator checks that cited sources exist and were retrieved and that numbers match the prediction or the evidence; it does not check that the reasoning is correct.
15. Phase 10 saved explanations cover a single model and seed (GRU, seed 42) using one local 7B model (`qwen2.5:7b` via Ollama on CPU) over 10 unseen engines (10 of 10 validated with prompt `v4`) plus 7 development engines (6 of 7 on `v4`; saved FD003 unit 54 is the earlier `v3` pass). The prompt (`explain_v4`) was tuned on observed failures from the development engines.
16. The 40 relevance labels in `data/knowledge_base/relevance_labels.csv` were assigned by an LLM (Claude) as a single annotator and have not yet been human-reviewed.
17. Axis 3 automatic retrieval evaluation uses seed 42 only.
18. Retrieval on macOS uses exact numpy search instead of FAISS (FAISS and PyTorch crash together there); the ranking is identical.
19. Small numeric differences between machines (for example LightGBM FD003 predictions differing by up to about 1.4 cycles between Windows and macOS/Linux) can change near-tied sensor rankings.
