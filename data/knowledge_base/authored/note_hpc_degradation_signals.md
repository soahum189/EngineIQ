---
doc_id: note_hpc_degradation_signals
title: HPC degradation in C-MAPSS and how it shows in the FD001 sensors
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [phm08_damage_propagation, cmapss_readme, results/phase8/sensor_trends.csv]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources and results by Claude on 2026-11-10; human review pending
---

# HPC degradation in C-MAPSS and how it shows in the FD001 sensors

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## How the degradation was simulated

In C-MAPSS, degradation of the high-pressure compressor (HPC) is simulated by changing two health parameters of that module, its flow and its efficiency (phm08_damage_propagation, Table 1). The changes follow an exponential trend in time, starting from a small random initial wear of at most 1% (phm08_damage_propagation). The engine's health index is the lowest of several normalized operating margins: the fan, LPC and HPC stall margins and an exhaust-gas-temperature margin. An engine counts as failed when this health index reaches zero (phm08_damage_propagation). Noise was added both to the degradation path (process noise, which also stands in for between-flight maintenance, so efficiency and flow do not fall monotonically) and to the sensor outputs (phm08_damage_propagation). FD001 has HPC degradation as its only fault mode (cmapss_readme).

## What the FD001 sensors do as an engine approaches failure

The numbers below were measured by EngineIQ on the FD001 training data (100 engines; results/phase8/sensor_trends.csv). "Change" is the median, over engines, of the mean of the last 10 cycles minus the mean of the first 10 cycles. rho is the Spearman correlation with the remaining useful life; a negative rho means the sensor rises as failure approaches.

| Sensor | Change | Engines rising | rho |
|---|---|---|---|
| T24 (s2), LPC outlet temperature | +1.2 °R | 100% | -0.63 |
| T30 (s3), HPC outlet temperature | +14.6 °R | 100% | -0.61 |
| T50 (s4), LPT outlet temperature | +24.8 °R | 100% | -0.70 |
| P30 (s7), HPC outlet total pressure | -2.3 psia | 0% | +0.68 |
| Ps30 (s11), HPC outlet static pressure | +0.75 psia | 100% | -0.72 |
| phi (s12), fuel flow / Ps30 | -2.0 pps/psi | 0% | +0.69 |
| Nf (s8) and NRf (s13), fan speeds | +0.17 rpm | 100% | -0.57 |
| Nc (s9), physical core speed | +20.3 rpm | 70% | -0.32 |
| NRc (s14), corrected core speed | +12.0 rpm | 57% | -0.20 |
| BPR (s15), bypass ratio | +0.096 | 100% | -0.67 |
| htBleed (s17), bleed enthalpy | +3.8 | 100% | -0.63 |
| W31 (s20), HPT coolant bleed | -0.47 lbm/s | 0% | +0.65 |
| W32 (s21), LPT coolant bleed | -0.28 lbm/s | 0% | +0.66 |
| P15 (s6), bypass duct pressure | 0.0 psia | 33% | -0.13 |

In short: in FD001 the temperatures T24, T30 and T50, the static pressure Ps30, the fan speeds, BPR and htBleed rise towards failure in every engine; P30, phi, W31 and W32 fall in every engine; the core speeds Nc and NRc mostly rise but not in all engines; P15 carries almost no trend. The changes are small compared with the sensor noise early in life, which is why single readings say little and models look at windows of many cycles.

## General engineering background (not from the cited sources)

- A compressor that loses efficiency needs more work for the same pressure rise, so its outlet temperature rises; the hotter flow also raises temperatures further downstream (T50).
- The rising temperatures are therefore consistent with an HPC efficiency loss, but in a closed-loop engine the controller also reacts, so the direction of a single sensor is not by itself a diagnosis.
- These trends describe the simulated FD001 fleet. They are averages over engines and do not prove what happens inside one particular engine.
