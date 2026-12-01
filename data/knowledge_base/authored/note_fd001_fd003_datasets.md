---
doc_id: note_fd001_fd003_datasets
title: What the FD001 and FD003 datasets contain, and what they do not tell you
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [cmapss_readme, ramasso_saxena_cmapss_review_2014, phm08_damage_propagation]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources by Claude on 2026-11-10; human review pending
---

# What the FD001 and FD003 datasets contain, and what they do not tell you

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## The four C-MAPSS subsets

NASA released four C-MAPSS turbofan subsets with known test answers (cmapss_readme; ramasso_saxena_cmapss_review_2014, Table 1):

| Subset | Operating conditions | Fault modes | Train engines | Test engines |
|---|---|---|---|---|
| FD001 | 1 (sea level) | 1: HPC degradation | 100 | 100 |
| FD002 | 6 | 1: HPC degradation | 260 | 259 |
| FD003 | 1 (sea level) | 2: HPC and fan degradation | 100 | 100 |
| FD004 | 6 | 2: HPC and fan degradation | 249 | 248 |

For FD004 the readme gives 248 training and 249 test engines, the other way round; the review's Table 1 and the data files themselves (counted by EngineIQ) have 249 training and 248 test engines, which is what the table shows.

The subsets differ mainly in the number of simultaneous fault modes and of operating conditions, and they increase in difficulty from FD001 to FD004 (ramasso_saxena_cmapss_review_2014). Results on different subsets are therefore not directly comparable (ramasso_saxena_cmapss_review_2014). EngineIQ uses FD001 and FD003.

## How each time series is built

Each time series is one engine of a fleet of the same type. Every engine starts with its own, unknown amount of initial wear and manufacturing variation, which counts as normal and not as a fault (cmapss_readme). The engine runs normally at first and develops a fault at some point. In the training files the fault grows until the engine fails; in the test files the series stops some time before failure, and a separate file gives the true remaining useful life (RUL) of each test engine (cmapss_readme). Each row is one operating cycle with 26 columns: the engine number, the cycle, three operational settings and 21 sensor measurements (cmapss_readme). The data contain sensor noise (cmapss_readme); the dataset authors added noise at several stages, including a mixture-distribution process noise and measurement noise on every output (phm08_damage_propagation).

## What is not known

- **Which fault a FD003 engine has.** The files give no per-engine fault label (cmapss_readme). See the note on fan degradation in FD003 for what the sensors suggest.
- **When the fault starts.** The onset is not marked in the data (cmapss_readme says only that a fault develops "at some point").
- **The health index.** The margins that define failure (stall margins and the HPT outlet temperature) were used to decide when an engine fails but were not given to users (phm08_damage_propagation).
- **Physical units of a real engine.** The data come from a simulation, and the column-to-sensor mapping (column N = the N-th sensor of the paper's Table 2) is a convention, not stated in the readme (see sensor_reference).

## General engineering background (not from the cited sources)

- Because test series stop early, a model must estimate RUL from a partial history; engines cut off early in life are harder to predict than engines close to failure.
