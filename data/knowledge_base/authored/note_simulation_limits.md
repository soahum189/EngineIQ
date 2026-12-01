---
doc_id: note_simulation_limits
title: Limits of the C-MAPSS simulation data
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [arias_chao_ncmapss_2021, phm08_damage_propagation, cmapss_users_guide_2007, ramasso_saxena_cmapss_review_2014]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources by Claude on 2026-11-10; human review pending
---

# Limits of the C-MAPSS simulation data

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## Why simulated run-to-failure data are used at all

Real run-to-failure data are rare: fielded systems seldom record a fault all the way to failure, collecting such data is slow and expensive, and operators often cannot share it (ramasso_saxena_cmapss_review_2014; arias_chao_ncmapss_2021). C-MAPSS data fill this gap with a high-fidelity simulation that includes noise and in which the effects of faults are partly masked by operating conditions (ramasso_saxena_cmapss_review_2014).

## Known gaps between C-MAPSS and real engines

- **Operating conditions.** The original C-MAPSS datasets represent only snapshots of a standard cruise phase, not full flights with climb and descent (arias_chao_ncmapss_2021). FD001 and FD003 use a single condition (see the datasets note).
- **Fault onset.** The start of the abnormal degradation does not depend on how the engine was operated, so the onset of a fault cannot be predicted from the data; only its evolution can (arias_chao_ncmapss_2021).
- **Fault types.** Degradation is represented only as changes of component flow and efficiency (phm08_damage_propagation; arias_chao_ncmapss_2021). Faults that do not show as flow or efficiency changes, and sensors such as vibration or oil-debris monitoring, are not part of the data (arias_chao_ncmapss_2021, for N-CMAPSS).
- **Maintenance.** Between-flight maintenance is not modelled explicitly; it is folded into the process noise (phm08_damage_propagation).
- **Noise.** The noise models were assumed from the literature because no real data were available to characterize true noise levels (phm08_damage_propagation). Inside the simulator the sensors are ideal; noise is added afterwards (cmapss_users_guide_2007; phm08_damage_propagation).
- **Transfer to real systems.** Because these factors are missing, models developed on C-MAPSS are often not transferable to real applications (arias_chao_ncmapss_2021).

## N-CMAPSS, the newer dataset

The N-CMAPSS dataset (arias_chao_ncmapss_2021) was built with the same simulator to close part of this gap: it uses real flight conditions recorded on a commercial jet, covering climb, cruise and descent, relates the onset of degradation to the operating history, and gives health and fault-class labels. Its authors note that it still uses accelerated ageing and a restricted set of fault types (arias_chao_ncmapss_2021). EngineIQ does not use N-CMAPSS.

## What this means for EngineIQ outputs

EngineIQ predictions, intervals and sensor attributions describe models trained on simulated engines. They show what the models learned from C-MAPSS, not the condition of any real engine.
