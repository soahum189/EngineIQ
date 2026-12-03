# Phase F3 Report: Overview, Accuracy & Uncertainty (`reports/ui_phase_3.md`)

## 1. What Was Built
- **`frontend/src/pages/Overview.tsx` (`/`)**: Server-computed headline verdict card (`Test-set accuracy is not distinguishable`), 5 navigable KPI cards, FD001/FD003 three-axis tables (Okabe-Ito fixed model colors, zero winner ranking/medals/colors), clickable 10-step `PipelineDiagram` SVG, documented `LIMITATIONS.md` list, and collapsible `RESULTS.md` Markdown report.
- **`frontend/src/pages/Accuracy.tsx` (`/accuracy`)**: Dataset/label (`raw|capped`)/model/seed/split controls synced via URL params, interactive ECharts `ForestPlot` showing overlapping 95% CIs, test summary metrics table with explicit NASA caveat, 6-pair bootstrap matrix with `not distinguishable` tags, predicted-vs-true scatter, signed-error arch plot, residual histogram, validation trajectory interval plot, worst test engines + cross-model overlap table, and cap/raw-label explainer panel.
- **`frontend/src/pages/Uncertainty.tsx` (`/uncertainty`)**: Split & nominal-level (`0.80|0.90|0.95`) controls, calibration curves vs ideal diagonal, before/after conformal width & critical-bucket grouped bars, full conformal table with binomial noise note, above-cap ceiling coverage breakdown (`11/100` FD001, `15/100` FD003), raw MC-Dropout bucket bar chart, multi-level interval fan chart, and LightGBM `boost_from_average=False` method diagnostic table.
- **`frontend/src/charts/AxisCharts.tsx`, `SeriesCharts.tsx`, `PipelineDiagram.tsx`**: Reusable ECharts wrappers with PNG export, responsive `ResizeObserver`, and keyboard-accessible `"View as table"` toggles.

## 2. Exact Commands Run
- `Set-Location frontend; npm run test; npm run typecheck; npm run lint` -> `3 passed (10 tests)` (including real-fixture parity assertions for Section 3.2 anchors across FD001 & FD003), `tsc --noEmit` 0 errors, `eslint --max-warnings=0` 0 warnings.
- `.venv\Scripts\python.exe "C:\...\scratch\run_e2e.py" e2e/phase3.spec.ts` -> exited 0 (`3 passed` across Overview, Accuracy, Uncertainty with chart/table toggle, Notices A & B, 0 console errors, 0 serious/critical `axe` violations).

## 3. Acceptance Criteria (Gate F3)
| Criterion | Result | Evidence |
| --- | --- | --- |
| Numbers on screen equal real CSV/API values (parity test) | **PASS** | `src/pages/__tests__/phase3.test.tsx` (100% pass across all 8 three-axis rows, FD001/FD003 test RMSEs/CIs/MAEs/NASA, conformal coverage & widths) |
| Confidence intervals visible on Overview, Accuracy, Uncertainty | **PASS** | `ForestPlot`, summary tables, paired bootstrap matrix, `IntervalFanChart` |
| No winner styling, medals, rank badges, or "best model" phrasing | **PASS** | Checked visually + asserted negative phrases in `phase3.test.tsx` |
| Live Playwright + `axe` + PNG screenshots pass | **PASS** | `e2e/phase3.spec.ts` (`3 passed`, `0` violations) |

## 4. Screenshots
- `reports/ui_screens/phase3_overview.png`
- `reports/ui_screens/phase3_accuracy.png`
- `reports/ui_screens/phase3_uncertainty.png`

## 5. Deviations & Repo Notes
- Discovered that held-out validation rows in `results/phase5/accuracy_table.csv` and `per_run_metrics.csv` emit `null` for `nasa_mean`, `nasa_std`, and `nasa`; updated `frontend/src/api/zod.ts` to type them `.nullable()`.
- Added DOM wrapper keys (`key="chart-table"` vs `key="chart-canvas"`) in `BaseChart.tsx` so toggling `"View as table"` never collides with ECharts container DOM ownership, and removed nested `role="img"` wrapper on `PipelineDiagram` SVG (`axe` `nested-interactive`).

## 6. Open Issues
- None. Proceed to **Phase F4**: **Attribution (`/attribution`)** and **Retrieval & KB (`/retrieval`)**.
