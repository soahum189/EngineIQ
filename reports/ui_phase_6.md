# Phase F6 Report: Training, Export, Summary, Presenter & CLI Tasks (`reports/ui_phase_6.md`)

## 1. What Was Built
- **`frontend/src/pages/Training.tsx` (`/training`)**: 40-run training manifest table (`train_seconds` omitted with honesty note), collapse-detector summary (`0` collapsed, min prediction SD `38.0` cycles), interactive epoch learning curve (`train_loss`, `val_loss`, `val_rmse_cycles`, plus tree note for LightGBM), reproduction CLI commands, static test note, and sanitized `configs/base.yaml`.
- **`frontend/src/pages/Export.tsx` (`/export`)**: Per-table CSV exports with `# source_file:` header, whitelisted PNG figure download links (`/v1/figures/{id}`), and client-side `JSZip` bundle builder (`engineiq_shareable_results_bundle.zip`) excluding all 27 `local_only` KB chunks with `MANIFEST.txt`.
- **`frontend/src/pages/PrintableSummary.tsx` (`/summary`)**: One-page A4 `@media print` executive summary containing all three notices (`A`, `B`, `C`), server headline, compact three-axis table, 4 key visuals (`ForestPlot`, `CalibrationPlot`, `GroupedBarsChart`, `LIMITATIONS.md`), and Print / Save PDF button.
- **`frontend/src/pages/Presenter.tsx` (`/present`)**: 10-slide keyboard-driven viva walkthrough (`ArrowLeft`/`ArrowRight`/`Space`), live ECharts embedded from real API data, elapsed viva timer (`MM:SS` pause/reset), slide jump dots, persistent notices, and Exit link.
- **`tasks.py`**: Added `ui2` (FastAPI v0.4.0 + built SPA at `/app`) and `ui2-dev` (Vite dev server at `:5173`) without altering any existing task definitions.

## 2. Exact Commands Run
- `Set-Location frontend; npm run test; npm run typecheck; npm run lint; npm run build` -> Vitest `6 passed (20 tests)`, `tsc --noEmit` 0 errors, `eslint --max-warnings=0` 0 warnings, `vite build` clean (`132.18 KB` gzipped initial JS entry).
- `.venv\Scripts\python.exe "C:\...\scratch\run_e2e.py" e2e/phase6.spec.ts` -> exited 0 (`1 passed (10.8s)`: ZIP bundle download, `@media print` A4 check, Presenter arrow-key navigation, Glossary modal, 0 console errors, 0 serious/critical `axe` violations).

## 3. Acceptance Criteria (Gate F6)
| Criterion | Result | Evidence |
| --- | --- | --- |
| Printable summary renders one clean A4 print layout with all notices & charts | **PASS** | `phase6_summary_print.png` + `phase6.test.tsx` |
| Presenter mode runs offline across 10 slides with keyboard navigation & timer | **PASS** | `phase6_presenter.png` + `phase6.spec.ts` |
| Export CSVs & ZIP bundle strictly exclude all 27 local-only chunks | **PASS** | `toShareableCsv` + `MANIFEST.txt` + `phase6.spec.ts` |
| `python tasks.py ui2` & `ui2-dev` added without modifying existing tasks | **PASS** | `tasks.py` |

## 4. Screenshots
- `reports/ui_screens/phase6_training.png`
- `reports/ui_screens/phase6_summary_print.png`
- `reports/ui_screens/phase6_presenter.png`

## 5. Deviations & Repo Notes
- None.

## 6. Open Issues
- Proceed to **Phase F7**: Final full E2E/unit verification, Prettier check, production `/app/` FastAPI serving verification, documentation suite, and frozen-file diff check.
