---
doc_id: sensor_reference
title: EngineIQ sensor reference for C-MAPSS sensors s1-s21
doc_type: sensor_reference
authors: EngineIQ authors
derived_from: [phm08_damage_propagation]
license: project-authored
redistribute: yes
review_status: checked by Claude against the cited source, configs and results on 2026-11-10; human review pending
---

# EngineIQ sensor reference: C-MAPSS sensors s1-s21

Synthesized note written for the EngineIQ knowledge base. It is not an official manual. All EngineIQ data come from a simulation (C-MAPSS) and must not be used for maintenance decisions.

## Source and verification

Symbols, descriptions and units follow Table 2 of Saxena, Goebel, Simon and Eklund (2008), "Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation" (doc_id phm08_damage_propagation, page 3). That table lists the 21 simulator outputs that were given to users as sensor data. Every row below was checked against it on 2026-11-10.

Column mapping: the dataset files name these columns only "sensor measurement 1" to "sensor measurement 21". EngineIQ, like most C-MAPSS studies, assumes that column sN is the N-th sensor row of Table 2. Neither the dataset readme nor the paper states this mapping explicitly.

## Sensor table

| ID | Symbol | What it measures | Unit | Used by EngineIQ |
|---|---|---|---|---|
| s1 | T2 | Total temperature at the fan inlet | °R | No: constant in FD001 and FD003 |
| s2 | T24 | Total temperature at the low-pressure compressor (LPC) outlet | °R | FD001, FD003 |
| s3 | T30 | Total temperature at the high-pressure compressor (HPC) outlet | °R | FD001, FD003 |
| s4 | T50 | Total temperature at the low-pressure turbine (LPT) outlet | °R | FD001, FD003 |
| s5 | P2 | Pressure at the fan inlet | psia | No: constant in FD001 and FD003 |
| s6 | P15 | Total pressure in the bypass duct | psia | FD001, FD003 |
| s7 | P30 | Total pressure at the HPC outlet | psia | FD001, FD003 |
| s8 | Nf | Physical fan speed | rpm | FD001, FD003 |
| s9 | Nc | Physical core speed | rpm | FD001, FD003 |
| s10 | epr | Engine pressure ratio, P50/P2 | dimensionless | FD003 only (constant in FD001) |
| s11 | Ps30 | Static pressure at the HPC outlet | psia | FD001, FD003 |
| s12 | phi | Ratio of fuel flow to Ps30 | pps/psi | FD001, FD003 |
| s13 | NRf | Corrected fan speed | rpm | FD001, FD003 |
| s14 | NRc | Corrected core speed | rpm | FD001, FD003 |
| s15 | BPR | Bypass ratio | dimensionless | FD001, FD003 |
| s16 | farB | Burner fuel-air ratio | dimensionless | No: constant in FD001 and FD003 |
| s17 | htBleed | Bleed enthalpy | dimensionless | FD001, FD003 |
| s18 | Nf_dmd | Demanded fan speed | rpm | No: constant in FD001 and FD003 |
| s19 | PCNfR_dmd | Demanded corrected fan speed | rpm | No: constant in FD001 and FD003 |
| s20 | W31 | High-pressure turbine (HPT) coolant bleed | lbm/s | FD001, FD003 |
| s21 | W32 | LPT coolant bleed | lbm/s | FD001, FD003 |

"Constant" means a standard deviation below 1e-6 in the training data of that subset; EngineIQ removes such sensors before training. FD001 and FD003 each have one operating condition (sea level), which is why the inlet conditions and the demanded speeds do not vary.

## Quantities that are not in the data files

The same table lists four further outputs that the dataset authors used to compute the health index that defines failure: the total temperature at the HPT outlet (T48, also called exhaust gas temperature, EGT) and the stall margins of the fan, the LPC and the HPC. They were not given to users, so EngineIQ cannot use them.

## General engineering background (not from the cited source)

- °R is degrees Rankine, an absolute temperature scale with Fahrenheit-sized degrees (1 °R = 5/9 K).
- psia is pounds per square inch, absolute; lbm/s is pound-mass per second; rpm is revolutions per minute.
- pps/psi is fuel flow in pounds per second divided by the static pressure Ps30 in psi.
- "Corrected" speeds normalize the physical speed to standard inlet conditions, so that engines running in different ambient conditions can be compared.
