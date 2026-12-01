---
doc_id: note_prognostics_scoring
title: Why late RUL predictions are penalized more, and how C-MAPSS results are compared
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [phm08_damage_propagation, ramasso_saxena_cmapss_review_2014]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources by Claude on 2026-11-10; human review pending
---

# Why late RUL predictions are penalized more, and how C-MAPSS results are compared

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## Early versus late predictions

For an engine, predicting failure too late is worse than predicting it too early, because the point of prognostics is to avoid failures (phm08_damage_propagation). The scoring function of the PHM08 challenge (EngineIQ reports it as the "NASA score") is therefore asymmetric around the true failure time: late predictions (estimated RUL larger than the true RUL) are penalized more than early ones, and in both directions the penalty grows exponentially with the error (phm08_damage_propagation). The same paper notes that the preference can change where early predictions carry a large economic cost and failures are not life-threatening (phm08_damage_propagation).

The authors of that score also suggested improvements: errors close to end of life matter more and could be weighted higher, and an aggregate score over a fleet can hide an algorithm that predicts well for some engines and badly for others (phm08_damage_propagation).

## Practical consequence for reading an EngineIQ prediction

A prediction that is too high (later than the truth) is the dangerous direction. When the predicted RUL and its interval are read for a decision about inspection timing, the lower end of the interval is the cautious value. (EngineIQ's own interval is described in the project note, engineiq_project_note.)

## Comparing results across papers

A review of about forty publications that used C-MAPSS found serious inconsistency in how performance was evaluated, so not all published comparisons are valid (ramasso_saxena_cmapss_review_2014). The subsets have different numbers of fault modes and operating conditions, so a result on one subset cannot be compared directly with a result on another (ramasso_saxena_cmapss_review_2014). The review recommends working through the subsets in order of complexity, from FD001 to FD004 (ramasso_saxena_cmapss_review_2014). FD001 was by far the most used subset in the reviewed papers (ramasso_saxena_cmapss_review_2014).

## General engineering background (not from the cited sources)

- RMSE treats early and late errors the same; the asymmetric score does not. Reporting both, on the same subset and the same test protocol, is the usual way to make a comparison fair.
- Details such as the RUL cap used for training labels and whether only the last window of each test engine is scored change the numbers, so they must match before two results are compared.
