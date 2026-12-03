# EngineIQ UI Wording & Mandatory Notices (`docs/UI_WORDING_AND_NOTICES.md`)

## Mandatory Persistent Notices (Non-Dismissible)

| Notice | Exact Text | Required Locations |
| --- | --- | --- |
| **Notice A** (Simulated prototype) | `"Research prototype on simulated C-MAPSS data. Not for maintenance or safety decisions."` | Persistent top `NoticeBar` on every route |
| **Notice B** (Relevance labels) | `"Relevance labels were assigned by an LLM (single annotator) and are not human-reviewed."` | Top `NoticeBar` on `/`, `/relevance`, `/summary`, `/present` + global `Footer` on every route |
| **Notice C** (Validator scope) | `"The validator checks that cited sources exist and were retrieved and that numbers match. It does not verify that the reasoning is correct."` | Top `NoticeBar` & alongside R1–R7 checklist on `/explanations`, `/explanations/spot-check`, `/summary`, `/present` |

## Wording & Numerical Honesty Rules
1. **No accuracy winner:** Official-test paired bootstrap tests yield `0 of 24` distinguishable comparisons (`3 of 12` on validation did not replicate). Use `"not distinguishable"` and `"within the confidence intervals"`. Never use `"best model"`, `"winner"`, `"tied for first"`, `"state of the art"`, `"reliable"`, or `"100% pass"`.
2. **Color encodes identity only:** Fixed Okabe-Ito palette identifies model families (`LSTM`, `GRU`, `CNN-LSTM`, `LightGBM`), never performance quality.
3. **Intervals always accompany RUL:** Every predicted RUL displays its conformal interval via `IntervalValue` (`18.4 cycles (90% interval 12.1 to 25.0)`).
4. **Small-sample transparency:** Display explicit sample counts `n` (e.g., `n = 10 pairs per model`, `n = 100 official test engines`, `±3 to 5 percentage points binomial SE`).
5. **Omitted / flagged artifacts:**
   - Never display `results/phase10/summary.json` `pass_rate` (`0.6296`, mixes debug-era failures).
   - Never expose `train_seconds` as speed (includes laptop sleep).
   - Flag automatic `tag_precision` as circular/saturated.
   - Flag the sensor-to-component mapping (`configs/sensor_to_component.yaml`) as unreviewed, highlighting low-confidence sensors `s6, s10, s12, s15, s17`.
   - Exclude all `27` `local_only` KB chunks (`phm08_damage_propagation`, `cmapss_readme`) from every CSV and ZIP export.
6. **Health thresholds (`configs/base.yaml`):**
   - `Healthy`: `RUL > 100`
   - `Warning`: `30 <= RUL <= 100` (boundaries `30` and `100` inclusive)
   - `Critical`: `RUL < 30`
   - Rendered with color + icon + text (`HealthBadge`).
7. **Attribution sign convention:** `delta = perturbed_prediction − original_prediction`. A negative delta means replacing the sensor drops predicted RUL, so that sensor was pushing predicted RUL **up**.
