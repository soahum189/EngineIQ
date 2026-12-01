---
doc_id: note_fan_degradation_fd003
title: Fan degradation and the two sensor patterns in FD003
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [cmapss_readme, cmapss_users_guide_2007, phm08_damage_propagation, results/phase8/sensor_trends.csv, results/phase8/sensor_change_by_engine.csv]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources and results by Claude on 2026-11-10; human review pending
---

# Fan degradation and the two sensor patterns in FD003

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## What the sources say

FD003 has one operating condition (sea level) and two fault modes: HPC degradation and fan degradation (cmapss_readme). C-MAPSS can degrade the fan through three health inputs, the fan efficiency, flow and pressure-ratio modifiers (cmapss_users_guide_2007, Table 1.1). The fan stall margin is one of the margins whose minimum defines the health index, so a fan fault can end an engine's life just as an HPC fault can (phm08_damage_propagation). The dataset does not say which engine has which fault mode: there are no per-engine fault labels in FD003 (cmapss_readme gives only the number and names of the fault modes per subset).

## What EngineIQ measured in the FD003 training data

On the 100 FD003 training engines (results/phase8/sensor_change_by_engine.csv; change = mean of the last 10 cycles minus mean of the first 10), the engines split cleanly into two groups by the direction of a set of sensors:

- **56 engines** behave like FD001: P30 (s7), phi (s12), W31 (s20) and W32 (s21) fall towards failure, BPR (s15) rises, and epr (s10) does not rise.
- **44 engines** show the opposite direction on all six of these sensors: P30, phi, W31, W32 and epr rise, and BPR falls.

The split is exact: every engine in which P30 rises also has rising phi, W31, W32 and epr and falling BPR, and every engine in which P30 falls shows the reverse. In FD001, which has only HPC degradation, no engine shows the second pattern (0 of 100 engines with rising P30).

Some sensors move the same way in both groups: T24 (s2), T30 (s3), T50 (s4), Ps30 (s11), the fan speeds Nf (s8) and NRf (s13) and htBleed (s17) rise towards failure in all 100 FD003 engines (results/phase8/sensor_trends.csv). The core speeds Nc (s9) and NRc (s14) rise in most but not all engines.

## How to read this

Because the 56-engine group matches the FD001 pattern and FD001 contains only HPC degradation, a plausible reading is that the 44-engine group is the fan-degradation mode. This is an inference by EngineIQ from sensor directions; the dataset does not confirm it, and EngineIQ never states which fault a particular engine has.

For a single FD003 engine, a rising P30 together with a falling BPR is a sign that the engine follows the second pattern; a falling P30 with a rising BPR points to the FD001-like pattern. Temperatures alone (T30, T50) cannot separate the two groups, because they rise in both.

## General engineering background (not from the cited sources)

- The fan sets the bypass flow, so a change in fan flow or efficiency is expected to shift the bypass ratio (BPR) and the fan and bypass-duct readings.
- With the fan-speed controller holding the fan speed, a degraded fan changes how the rest of the engine has to work, which is why the core pressures and coolant bleeds also move.
