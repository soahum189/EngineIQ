# Knowledge-base tagging rules (Phase 8)

Tags are added by `src/engineiq/rag/tagging.py` when `python -m engineiq.rag.build_kb` runs. Every chunk starts with `tag_review_status: "auto"`; it becomes `"reviewed"` only after a person has checked its tags. Tags describe what a passage talks about. They never state which fault a particular engine has (FD003 has no per-engine fault labels).

## Sensor tags (`sensor_tags`, values s1-s21)

- A chunk gets `sN` when its text contains the sensor's symbol from Saxena et al. (2008), Table 2, or the literal id `sN`.
- Symbols are matched case-sensitively as whole tokens (not inside longer words), longest first, so `Nf_dmd` gives s18 and not also s8.
- Symbol list: T2 s1, T24 s2, T30 s3, T50 s4, P2 s5, P15 s6, P30 s7, Nf s8, Nc s9, epr s10, Ps30 s11, phi s12, NRf s13, NRc s14, BPR s15, farB s16, htBleed s17, Nf_dmd s18, PCNfR_dmd s19, W31 s20, W32 s21.
- Known gap: the upper-case spelling "EPR" is not matched as s10.

## Component tags (`component_tags`)

Same vocabulary as `configs/sensor_to_component.yaml`: Fan, LPC, HPC, Core, LPT, Combustor, Engine_level, Cooling. Matching is case-insensitive on whole words:

| Tag | Matches |
|---|---|
| Fan | "fan" |
| LPC | "LPC", "low-pressure compressor" |
| HPC | "HPC", "high-pressure compressor" |
| Core | "core" |
| LPT | "LPT", "low-pressure turbine" |
| Combustor | "combustor", "burner" |
| Engine_level | "engine pressure ratio" |
| Cooling | "coolant", "cooling" |

Known gaps: the vocabulary has no tag for the high-pressure turbine (HPT), so HPT text gets no component tag; "core" also matches general uses of the word.

Circularity rule (limitation h): retrieval queries are built from sensor symbols and descriptions, never from these component tags, because the tags are also used by the automatic relevance proxy in Phase 11.

## Fault-mode tags (`fault_mode_tags`)

- `HPC_degradation`: "HPC" or "high-pressure compressor" followed by degradation, deterioration or fault.
- `fan_degradation`: "fan" followed by degradation, deterioration or fault.

## Review

The authors review the tags (BLOCKED_ON_HUMAN, see `reports/BLOCKERS.md`), correct any wrong tag in the chunk files, and set `tag_review_status` to `"reviewed"`. Rule changes go in this file and in `tagging.py` together.
