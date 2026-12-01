# EngineIQ: Do Accuracy, Calibrated Uncertainty, and Retrieval-Grounded Explanations Agree on Turbofan Remaining Useful Life?

> **Draft status:** Trial research paper (three-axis edition, 2026-12-01). Generated from verified project artifacts in `results/`, `configs/`, `prompts/`, and `data/`. **Pending human tasks before final submission:** (1) human spot-check ratings in `results/phase10/spot_check.csv` (`0/17` filled), and (2) human review of the 40 LLM-assigned relevance labels in `data/knowledge_base/relevance_labels.csv`.

---

## Abstract

Remaining-useful-life (RUL) prognostics studies typically rank architectures by point-prediction error alone. We ask a broader question: *when predicting RUL for simulated aircraft turbofan engines, does the most accurate model also yield the most trustworthy uncertainty intervals and the most useful evidence-grounded explanations, or do these three axes diverge?* Using the NASA C-MAPSS **FD001** and **FD003** subsets under an identical, leakage-controlled, untuned training protocol across five random seeds (40 runs total), we evaluate four predictors—**LSTM**, **GRU**, **CNN-LSTM**, and **LightGBM**—along three axes: (1) **Axis 1 (Accuracy)** via engine-level paired bootstrap confidence intervals, (2) **Axis 2 (Uncertainty)** via Monte Carlo Dropout, quantile regression, and split-conformal calibration, and (3) **Axis 3 (RAG Compatibility)** via occlusion-driven hybrid retrieval (BM25 + dense embeddings fused with Reciprocal Rank Fusion) and locally executed LLM explanations (`qwen2.5:7b`) checked by a seven-rule citation and numeric-consistency validator (R1–R7). Across **24** paired official test-set comparisons (raw and capped RUL across both subsets), **0 of 24** model pairs are statistically distinguishable (`test_raw` RMSE `14.14–14.90` cycles). After split-conformal widening, held-out validation coverage reaches `0.882–0.903` (nominal `0.90`), and a capped-versus-raw comparison reveals that much of the raw-test coverage shortfall is an artifact of the standard 125-cycle RUL cap (`11` FD001 and `15` FD003 test engines exceed 125). We also document and fix a ceiling-induced LightGBM upper-quantile collapse (`boost_from_average=False`). On Axis 3, LightGBM produces the narrowest conformal intervals (`34.2–37.0` cycles vs. `41.3–44.7`) alongside the lowest raw-test coverage (`0.765–0.803`) and lowest evidence overlap with neural models (`0.638–0.650` vs. `0.683–0.730`). With prompt `explain_v4`, `10 of 10` unseen GRU test engines pass automated R1–R7 validation. Overall, no single model wins across all three axes; the contribution of EngineIQ is an honest, auditable, multi-axis evaluation protocol rather than an accuracy record.

**Keywords:** Remaining useful life, C-MAPSS, turbofan prognostics, conformal prediction, occlusion attribution, retrieval-augmented generation, explainable AI.

---

## 1. Introduction

Data-driven prognostics for aircraft turbofan engines frequently compares sequence neural networks and gradient-boosted trees by reporting test-set Root Mean Squared Error (RMSE) or the asymmetric NASA scoring function. However, deployment-oriented decision support—even in research prototypes—requires more than a single point estimate: operators need calibrated uncertainty bounds and transparent justifications grounded in domain references.

In this study, we investigate whether model selection changes when evaluated jointly on **accuracy**, **uncertainty calibration**, and **RAG explanation compatibility**:

1. **Controlled multi-axis comparison:** We train LSTM, GRU, CNN-LSTM, and LightGBM under an identical untuned protocol with strict engine-level splitting and train-only scaling (`results/phase3`, `results/phase5`).
2. **Failure-mode diagnosis in uncertainty:** We show that raw MC Dropout intervals are badly overconfident (`49%–60%` test coverage), restore nominal validation coverage via split-conformal widening, expose the 125-cycle RUL label-ceiling artifact, and isolate a label-ceiling bug in LightGBM upper-quantile heads (`results/phase6`, `results/paper`).
3. **Evidence-grounded RAG with automated checks:** We pair per-engine occlusion attribution (`results/phase7`, `results/phase11`) with a 13-document / 162-chunk knowledge base, hybrid BM25 + dense RRF retrieval (`results/phase8`, `results/phase9`), and a local `qwen2.5:7b` generator gated by a deterministic seven-rule validator (`results/phase10`), backed by an interactive 11-page audit UI (`src/engineiq/dashboard/`).

**Prototype notice:** All experiments use simulated NASA C-MAPSS data. EngineIQ is a research prototype and is not certified for aviation maintenance or safety decisions (`LIMITATIONS.md`).

---

## 2. Data and Problem Setup

We evaluate on NASA C-MAPSS **FD001** (single fault mode: High-Pressure Compressor [HPC] degradation) and **FD003** (two fault modes: HPC and fan degradation, without per-engine fault labels). Each subset contains 100 official test engines (`data/raw/`, verified in `results/phase1/dataset_verification.json`).

- **Feature selection & scaling:** Sensors with near-zero variance (std `< 1e-6`) are dropped, retaining **18 features** for FD001 (3 operating settings + 15 sensors) and **19 features** for FD003 (`results/phase3/split_manifest_*.json`). A `MinMaxScaler` is fitted exclusively on training engines.
- **Labeling & windowing:** Training and validation targets use the standard piecewise-linear RUL cap `RUL = min(max_cycle - cycle, 125)` with sliding windows of `30` cycles (`30` is the maximum fixed window fitting the shortest FD001 test trajectory of `31` cycles).
  - **FD001:** `14,241` training windows (80 engines; `30.3%` at the 125-cycle cap) and `3,490` validation windows (20 engines; `28.9%` at cap).
  - **FD003:** `17,692` training windows (80 engines; `43.6%` at cap) and `4,128` validation windows (20 engines; `39.4%` at cap).
- **Official test splits:** Each test set is evaluated on the last 30-cycle window of its 100 test engines against both **raw official RUL** (reaching `145` cycles; `11` FD001 and `15` FD003 engines exceed `125`) and **capped RUL** (`min(RUL, 125)`), as logged in `results/paper/counts.csv`.
- **Health states:** Predicted RUL is mapped to `Healthy` (`> 100`), `Warning` (`30–100`), and `Critical` (`< 30`) (`configs/base.yaml`).

---

## 3. Methodology

### 3.1 Predictors and Training Protocol
All models share an untuned baseline recipe across five seeds (`42–46`; `40` total runs, `0` failed):
- **LSTM & GRU:** 2 recurrent layers, hidden size `64`, dropout `0.2` (`56,897` and `43,201` parameters).
- **CNN-LSTM:** 1D convolution (`32` channels, kernel `3`) followed by 1 LSTM layer (`64` hidden, dropout `0.2`, `28,961` parameters).
- **Neural training:** Adam (`lr = 1e-3`, `weight_decay = 1e-5`), batch size `128`, up to `40` epochs, `ReduceLROnPlateau`, and early stopping (`patience = 6`) on validation MSE.
- **LightGBM:** `500` trees, `lr = 0.05`, `max_depth = 6`, early stopping `30`, operating on `7` engineered statistics per feature (`mean`, `std`, `min`, `max`, `slope`, `last`, `delta`). Because training uses `deterministic=True`, all five seeds yield identical trees (`std = 0.00`).

### 3.2 Axis 1: Accuracy and Paired Bootstrap Testing
We report RMSE, MAE, and the asymmetric NASA prognostics score. To avoid treating window-level samples as independent, `95%` confidence intervals and pairwise model comparisons use `2,000` paired **engine-level** bootstrap resamples (`results/phase5/accuracy_table.csv`, `pairwise_tests.csv`). A model pair is marked *distinguishable* only if the `95%` CI of the seed-averaged RMSE difference excludes zero.

### 3.3 Axis 2: Uncertainty and Split-Conformal Calibration
Neural models estimate `80%`, `90%`, and `95%` Gaussian intervals from `50` MC Dropout passes (`mc_passes = 50`). LightGBM uses separate quantile regression heads (`alpha in {0.025, 0.05, 0.1, 0.5, 0.9, 0.95, 0.975}`).

Because `30.3%–43.6%` of training windows sit at `125`, LightGBM's default boosting initialization (`boost_from_average=True`) caused upper-quantile heads (`0.90`, `0.95`, `0.975`) to stop at iteration `1` and predict `125` everywhere (`results/paper/lgbm_quantile_check.csv`). Setting `boost_from_average=False` (chosen strictly on validation pinball loss: `2.11` at `0.90`, `1.43` at `0.95`) resolved the collapse.

To correct raw miscalibration, we apply **split-conformal widening** (`evaluation/conformal.py`) averaged over `20` random 10-vs-10 engine splits of the validation set: the calibration half determines additive margin `q` so `[lo - q, hi + q]` achieves target coverage on held-out validation engines.

### 3.4 Attribution, Retrieval, and RAG Validation (Axis 3 & Phase 10)
- **Attribution (`results/phase7/`):** Global permutation importance (`10` repeats) and per-engine feature occlusion (replacing each feature across the 30-cycle window with its training mean; `delta = occluded - original`). Rank agreement across seeds and models is measured with Kendall's tau and top-5 overlap.
- **Knowledge Base & Hybrid Retrieval (`results/phase8/`, `phase9/`):** `13` curated documents (`162` chunks of `300–450` tokens with `50`-token overlap; `24` chunks `< 300` tokens), including the C-MAPSS user guide (`59` chunks), PHM08 damage propagation paper (`25`), Ramasso & Saxena review (`28`), N-CMAPSS (`26`), and project-authored notes. Queries built from prediction facts and top occlusion sensors are retrieved via **BM25** and **dense** (`BAAI/bge-small-en-v1.5`, FAISS `IndexFlatIP`) fused by Reciprocal Rank Fusion (`rrf_k = 60`, top `5`).
- **Explanation Generation & Validator (`results/phase10/`):** Local `qwen2.5:7b` (Ollama, CPU, `temperature = 0.0`, `max_tokens = 400`, active prompt `explain_v4`) outputs structured JSON checked against **R1–R7**: valid schema (R1), cited chunks exist (R2), cited chunks were retrieved (R3), citations per finding (R4), numbers/health state/summary sensors match prediction or evidence (R5), no ungrounded manual/regulator terms (R6), and simulation disclaimer attached in code (R7). One automatic retry is allowed on failure; otherwise status is `unavailable`.

---

## 4. Results

### 4.1 Three-Axis Summary

| Dataset | Model | RMSE Raw (95% CI) | RMSE Capped | NASA Raw | 90% Cov. Val | 90% Cov. Test Raw | 90% Cov. Test Capped | Mean Width (cyc) | `sensor_hit@5` | Evidence Overlap | Mean Rel. Label* |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FD001 | CNN-LSTM | 14.90 (12.54–17.12) | 13.61 | 392.8 | 0.893 | 0.863 | 0.890 | 42.7 | 0.962 | 0.716 | 1.40 |
| FD001 | GRU | 14.83 (12.45–17.02) | 13.54 | 361.1 | 0.891 | 0.852 | 0.881 | 41.3 | 0.956 | 0.723 | 1.00 |
| FD001 | LightGBM | 14.18 (11.72–16.60) | 12.87 | 309.6 | 0.896 | 0.803 | 0.892 | 37.0 | 0.964 | 0.638 | 1.40 |
| FD001 | LSTM | 14.82 (12.59–16.91) | 13.50 | 361.2 | 0.889 | 0.863 | 0.892 | 42.9 | 0.960 | 0.730 | 1.60 |
| FD003 | CNN-LSTM | 14.14 (11.99–16.37) | 12.35 | 351.9 | 0.899 | 0.829 | 0.878 | 43.4 | 0.968 | 0.683 | 1.00 |
| FD003 | GRU | 14.20 (11.87–16.49) | 12.42 | 335.9 | 0.903 | 0.851 | 0.896 | 44.6 | 0.944 | 0.709 | 1.00 |
| FD003 | LightGBM | 14.16 (11.91–16.56) | 12.45 | 372.0 | 0.882 | 0.765 | 0.880 | 34.2 | 0.938 | 0.650 | 1.00 |
| FD003 | LSTM | 14.58 (12.45–16.68) | 12.77 | 347.3 | 0.900 | 0.840 | 0.880 | 44.7 | 0.950 | 0.726 | 1.40 |

*Source: `results/phase12/three_axis.csv` and `RESULTS.md`. \*Mean relevance labels (`0/1/2`, `n = 5` pairs per dataset-model cell) were assigned by an LLM (Claude), single annotator, and are not yet human-reviewed.*

### 4.2 Axis 1: No Accuracy Winner
Across `24` paired official test comparisons (`6` model pairs × `2` subsets × `raw`/`capped`), **0 of 24** pairs have a 95% bootstrap CI excluding zero (`results/phase12/axis1_verdicts.csv`). Bootstrap CI half-widths (~`2.3` RMSE cycles) dwarf the largest between-model test gap (`0.69` on FD001; `0.43` on FD003). Error decomposition (`results/paper/test_error_by_bucket.csv`) shows near-zero error near end-of-life (`< 30`: RMSE `2.24–5.35`), over-prediction in mid-life (`50–100`: RMSE `15.35–18.73`, accounting for `45.6%–58.5%` of total MSE), and ceiling under-prediction above `125` (`> 125`: RMSE `20.70–22.81`).

### 4.3 Axis 2: Calibration vs. Width Trade-off and the Label Ceiling
Pre-conformal MC Dropout intervals cover only `0.490–0.604` of official raw test targets (`0.690–0.710` for LightGBM). Conformal widening brings held-out validation coverage to `0.882–0.903`. Crucially, test coverage evaluated against **capped** labels (`0.878–0.896`) is consistently higher than against **raw** labels (`0.765–0.863`), confirming that the raw-test shortfall is driven mainly by engines whose true RUL exceeds `125`. Across models, **LightGBM** gives the sharpest intervals (`34.2–37.0` cycles) but the lowest raw-test coverage (`0.765–0.803`), whereas neural models achieve higher raw coverage (`0.829–0.863`) at wider widths (`41.3–44.7` cycles).

### 4.4 Attribution, Retrieval, and Phase 10 Explanations
- **Attribution:** Sensors `s11`, `s9`, `s12`, and `s7` dominate permutation importance across every model; no operating setting reaches any top five (`results/phase7/permutation_importance.csv`). Between-model Kendall's tau is high for GRU vs. LSTM (`0.90` on FD001, `0.80` on FD003) and lower between LightGBM and neural models (`0.46–0.71`). Component roll-up places HPC in the top three everywhere, though the sensor-to-component map (`configs/sensor_to_component.yaml`) is unreviewed by a domain expert.
- **Retrieval (`20` draft gold queries):** RRF achieves `recall@5 = 0.671`, `MRR = 0.698`, `nDCG@5 = 0.608`, compared with BM25 (`0.671`, `0.696`, `0.598`) and dense (`0.592`, `0.626`, `0.532`). All paired confidence intervals include zero (`results/phase9/retrieval_paired.csv`), indicating no clear RRF advantage on this small draft set.
- **Axis 3 & Relevance (`results/phase11/`):** Automatic `sensor_hit@5` saturates at `0.938–0.968`; LightGBM shows the lowest evidence overlap with other models (`0.638–0.650`). On the 40 Claude-assigned relevance pairs (`n = 10` per model across both subsets), `mean_label` ranges from `1.0` (GRU) to `1.5` (LSTM), with `share_useful` `0.9–1.0` and `share_sufficient` `0.1–0.5`; confidence intervals overlap heavily across models.
- **Phase 10 Validation (`results/phase10/`):** Iterating from `explain_v1` (engine ID leak, R5 fail) through `explain_v2` (bare chunk IDs, R2 fail) and `explain_v3` (`5/7`, health-state mismatch) to `explain_v4@eeccb2bc63ac` yielded **`10 of 10` validated explanations on unseen GRU test engines** (`9` on first attempt; FD001 unit `50` on retry) and **`6 of 7`** on the development set (`FD003_gru_42_54.json` retains the earlier `v3` pass). Human reasoning review in `results/phase10/spot_check.csv` remains **`[PENDING HUMAN REVIEW: 0/17 rated]`**.

---

## 5. Discussion and Limitations

The empirical evidence answers our research question clearly: **accuracy does not select a model, while uncertainty sharpness and RAG behavior trade off.** LightGBM minimizes interval width (`34.2–37.0` cycles) at the expense of raw-test coverage (`0.765–0.803`) and diverges most from neural models in retrieved evidence (`0.638–0.650` overlap). Neural models preserve higher raw-test coverage (`0.829–0.863`) with wider intervals (`41.3–44.7`) and stronger cross-model attribution consensus.

Key limitations (`LIMITATIONS.md`):
1. **Simulated data & label ceiling:** C-MAPSS models cruise snapshots with simplified degradation; the 125-cycle cap guarantees under-prediction on `11` FD001 and `15` FD003 test engines.
2. **Untuned baseline protocol:** Null accuracy differences apply to this shared untuned recipe, not the theoretical ceiling of any architecture.
3. **Validation reuse:** The 20 held-out validation engines serve for both early stopping and conformal split calibration.
4. **Small evaluation sets & single-annotator/LLM labels:** Retrieval gold queries (`n = 20`) and relevance pairs (`n = 40`, Claude-assigned, unreviewed) yield wide confidence intervals; Phase 10 explanations cover `GRU` seed `42` only (`17` files), and human reasoning review (`spot_check.csv`) is pending.
5. **Unreviewed component map:** Low-confidence sensor-to-component tags (`s6`, `s10`, `s12`, `s15`, `s17`) make tag-precision proxies circular and unsuited as physical proof.

---

## 6. Conclusion

Across NASA C-MAPSS FD001 and FD003, LSTM, GRU, CNN-LSTM, and LightGBM are statistically indistinguishable in test accuracy (`0/24` pairs separated), yet differ meaningfully in conformal interval width, raw-test coverage, and retrieved evidence. By exposing label-ceiling artifacts, fixing quantile-head collapse, enforcing deterministic citation/number checks (R1–R7), and packaging every artifact into a live audit dashboard, EngineIQ demonstrates an honest, reproducible blueprint for multi-axis evaluation in safety-adjacent prognostics.

---

## Appendix: Claim-to-Source Index

| Section / Claim | Source Artifact |
|---|---|
| Dataset counts, cap fractions, test engines > 125 | `results/paper/counts.csv`, `results/phase1/dataset_verification.json` |
| Axis 1 RMSE, CIs, NASA scores, paired verdicts | `results/phase5/accuracy_table.csv`, `pairwise_tests.csv`, `results/phase12/axis1_verdicts.csv` |
| Bucketed error structure (mid-life & ceiling) | `results/paper/test_error_by_bucket.csv` |
| Axis 2 conformal coverage, widths, LightGBM fix | `results/phase6/uncertainty_table.csv`, `results/paper/lgbm_quantile_check.csv` |
| Permutation importance & rank stability | `results/phase7/permutation_importance.csv`, `stability.csv`, `component_importance.csv` |
| KB stats & retrieval metrics (`n = 20` gold queries) | `results/phase8/kb_stats.json`, `results/phase9/retrieval_metrics.csv`, `retrieval_paired.csv` |
| Axis 3 automatic metrics & relevance summary | `results/phase11/axis3_summary.csv`, `axis3_overlap.csv`, `relevance_summary.csv` |
| Phase 10 explanations & pending human spot-check | `results/phase10/summary.csv`, `failures.jsonl`, `spot_check.csv`, `prompts/explain_v4.txt` |
| Three-axis synthesis | `results/phase12/three_axis.csv`, `RESULTS.md` |
