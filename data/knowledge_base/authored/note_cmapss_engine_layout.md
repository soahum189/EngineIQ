---
doc_id: note_cmapss_engine_layout
title: The simulated C-MAPSS engine, its modules and station labels
doc_type: synthesized_note
authors: EngineIQ authors
derived_from: [cmapss_users_guide_2007, phm08_damage_propagation, ramasso_saxena_cmapss_review_2014]
license: project-authored
redistribute: yes
review_status: written and checked against the cited sources by Claude on 2026-11-10; human review pending
---

# The simulated C-MAPSS engine, its modules and station labels

Synthesized note, not an official manual; based on a simulation dataset. It must not be used for maintenance decisions.

## What is simulated

C-MAPSS (Commercial Modular Aero-Propulsion System Simulation) is a NASA simulation of a large commercial turbofan engine in the 90,000 lb thrust class, written in MATLAB and Simulink (cmapss_users_guide_2007; phm08_damage_propagation). Its atmospheric model covers altitudes from sea level to 40,000 ft, Mach numbers from 0 to 0.90 and sea-level temperatures from -60 to 103 °F (cmapss_users_guide_2007).

The engine has five rotating components that can be degraded: the fan, the low-pressure compressor (LPC), the high-pressure compressor (HPC), the high-pressure turbine (HPT) and the low-pressure turbine (LPT). The simulator takes 14 inputs: fuel flow plus 13 health-parameter inputs, which are efficiency, flow and (for the fan, LPC and HPC) pressure-ratio modifiers for these components (cmapss_users_guide_2007, Table 1.1; phm08_damage_propagation, Table 1).

## The control system

The simulated engine runs with its own controller: a fan-speed controller, three high-limit regulators (core speed, engine pressure ratio and HPT exit temperature), a regulator that stops the static pressure at the HPC exit (Ps30) from going too low, and acceleration and deceleration limiters for the core speed (cmapss_users_guide_2007; phm08_damage_propagation). The C-MAPSS datasets were generated in this closed-loop configuration (phm08_damage_propagation). The sensors and actuators inside the simulator are ideal, without dynamics, delays, errors or biases (cmapss_users_guide_2007); the dataset authors added noise to the outputs afterwards (see the note on the FD001 and FD003 datasets).

## Station labels used in the sensor names

The output table of the user's guide names quantities by station: 2 is the fan inlet, 21 the fan outlet, 24 the LPC outlet, 30 the HPC outlet, 40 the burner (combustor) outlet, 45 and 48 the HPT outlet, 50 the LPT outlet, and 15 the bypass duct (cmapss_users_guide_2007, Table 1.2). So T30 is the total temperature at the HPC outlet, Ps30 the static pressure there, and T50 the total temperature at the LPT outlet. Nf and Nc are the physical fan and core speeds; NRf and NRc are the corrected speeds. The full list of the 21 sensors in the data files is in the EngineIQ sensor reference (doc_id sensor_reference).

Of the 58 outputs available from the model, 21 were given to dataset users as sensor data (phm08_damage_propagation). The stall margins and the HPT outlet temperature T48 were used only to compute the health index that decides when an engine has failed, and are not in the data files (phm08_damage_propagation, Table 2).

## General engineering background (not from the cited sources)

- In a two-spool turbofan the fan and LPC sit on the low-pressure shaft driven by the LPT; the HPC sits on the high-pressure (core) shaft driven by the HPT.
- Air passes the fan; part of it goes through the bypass duct and the rest goes through the LPC, the HPC, the combustor, the HPT and the LPT, in that order.
- Because the components are linked by shafts and by the controller, a fault in one component also changes temperatures, pressures and speeds measured elsewhere.
