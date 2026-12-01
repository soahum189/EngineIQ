---
doc_id: engineiq_project_note
title: How to read EngineIQ outputs
doc_type: project_note
authors: EngineIQ authors
derived_from: [configs/base.yaml, src/engineiq/evaluation/health.py, src/engineiq/evaluation/attribution.py, src/engineiq/service/app.py, results/phase6/uncertainty_table.csv]
license: project-authored
redistribute: yes
review_status: checked by Claude against the cited source, configs and results on 2026-11-10; human review pending
---

# How to read EngineIQ outputs

Project note written for the EngineIQ knowledge base. It defines EngineIQ's own terms and is traceable to the project's configuration and code. It is not an official manual. All EngineIQ data come from the C-MAPSS simulation and must not be used for maintenance decisions.

## Remaining useful life and the cap of 125 cycles

EngineIQ predicts the remaining useful life (RUL) of a simulated turbofan engine in operating cycles. During training the label is the number of cycles left before failure, capped at 125: an engine with 200 cycles left is labelled 125. Early in an engine's life the models therefore learn a flat value, and their predictions stay close to or below 125 even when the true RUL is higher. On the official test sets the true RUL reaches 145 cycles, so engines with a true RUL above 125 are always under-predicted.

## Datasets

EngineIQ uses two C-MAPSS subsets. FD001 has one operating condition and one fault mode, high-pressure compressor (HPC) degradation. FD003 has one operating condition and two fault modes, HPC degradation and fan degradation, but the data do not say which engine has which fault. EngineIQ never states which fault a particular engine has.

## Health states

The predicted RUL is mapped to a health state. Healthy: more than 100 cycles. Warning: from 30 to 100 cycles, both boundaries included. Critical: fewer than 30 cycles.

## The 90% interval

Every prediction comes with an interval meant to contain the true RUL nine times out of ten. For the neural models (LSTM, GRU, CNN-LSTM) the raw interval comes from MC Dropout, 50 stochastic passes of the network. For LightGBM it comes from separate models trained for the 5th and 95th percentiles. The raw intervals were too narrow, so each is widened by a constant fitted on validation engines (split-conformal calibration). After widening, the intervals contained the true RUL for 0.765 to 0.863 of the official test engines against raw labels, and 0.878 to 0.896 against capped labels; most of the shortfall comes from the engines whose true RUL is above the cap. The lower bound shown in the service is never below 0, the upper bound is not clipped at 125, and the shown interval is widened, when needed, so that it contains the shown prediction.

## Top sensors and their direction

The top sensors come from occlusion. For one 30-cycle window, each input's trace is replaced by its average over the training data, the model predicts again, and delta = new prediction minus original prediction, in cycles. A negative delta means the sensor was pushing the predicted RUL up (towards a healthier engine); a positive delta means it was pushing the predicted RUL down. The three sensors with the largest absolute delta are shown. These are statements about the model, not proof of a physical cause.
