# Phase F5 Report: Explanations, Spot-Check & Relevance (`reports/ui_phase_5.md`)

## 1. What Was Built
- **`frontend/src/pages/Explanations.tsx` (`/explanations`)**:
  - Engine picker synced via URL query params (`dataset`, `model`, `unit`), pre-highlighting units with saved explanations.
  - Independent live `/v1/predict` card displaying `IntervalValue` (always containing prediction), `HealthBadge`, official test label, top-3 occlusion sensors in plain words (`pushing RUL up/down by N cycles`), FD003 LightGBM variance tooltip, and calibration service notes.
  - Cache-first `/v1/explain` execution with live `Generating` timer (`30–120s` CPU note, `300s` timeout), `AbortController` `Cancel`, duplicate-request guard, non-crashing `503` handler keeping live predictions visible, `insufficient_evidence` badge, validator `R1–R7` checklist beside **Notice C**, clickable `CitationChip` -> `ChunkDrawer` + inline evidence highlighting, and the 17-file saved gallery + `failures.jsonl` viewer (**never** exposing `summary.json` `pass_rate`).
- **`frontend/src/pages/SpotCheck.tsx` (`/explanations/spot-check`)**:
  - Single-explanation-at-a-time review workbench with cited chunk inspector, keyboard shortcuts (`Y`, `N`, `←`/`→`), `"X of 17 rated"` progress badge, and `PUT /v1/spot-check` persistence.
- **`frontend/src/pages/Relevance.tsx` (`/relevance`)**:
  - Pinned **Notice B**, human/LLM relevance summary chart & bootstrap CI table (`n = 10` pairs per model), secondary Axis 3 automatic metrics flagged circular/saturated, 40-pair editor (`PUT /v1/relevance-labels`, `relevance_labels_before_edit.csv` backup on first write, `human_reviewed` tag on changed rows), and **"Re-run relevance evaluation"** (`POST /v1/relevance/rerun`).

## 2. Exact Commands Run
- `Set-Location frontend; npm run test; npm run typecheck; npm run lint` -> Vitest `5 passed (16 tests)` (including MSW tests for 503, generating+cancel, insufficient_evidence, SpotCheck & Relevance edits), `tsc --noEmit` 0 errors, `eslint --max-warnings=0` 0 warnings.
- `.venv\Scripts\python.exe "C:\...\scratch\run_e2e.py" e2e/phase5.spec.ts` -> exited 0 (`3 passed (11.0s)`: Explanations cached + Notice C, Generating/Cancel + 503 resilience, SpotCheck + Relevance + Notice B, 0 console errors, 0 serious/critical `axe` violations).

## 3. Acceptance Criteria (Gate F5)
| Criterion | Result | Evidence |
| --- | --- | --- |
| Read-only Explanations works cleanly including `503`, `generating`, `insufficient_evidence`, and failure states | **PASS** | `phase5.test.tsx` + `phase5.spec.ts` |
| Spot-check and Relevance editors validate labels cleanly and preserve backups on writes | **PASS** | Backend `test_results_api.py` + MSW `phase5.test.tsx` + live Playwright `phase5.spec.ts` |
| Notices B & C visible where required; aggregate `pass_rate` never exposed | **PASS** | Asserted in `phase5.test.tsx` & `phase5.spec.ts` |

## 4. Screenshots
- `reports/ui_screens/phase5_explanations.png`
- `reports/ui_screens/phase5_spot_check.png`
- `reports/ui_screens/phase5_relevance.png`

## 5. Deviations & Repo Notes
- Replaced raw `fetch` inside `Explanations.tsx` cache pre-loader with shared `apiGet` helper so cross-realm `AbortSignal` handling works uniformly in both browsers and `jsdom`.
- Confirmed during live Playwright testing that Ollama (`qwen2.5:7b`) can enter real generation on uncached units; isolated `e2e/phase5.spec.ts` 503 check via Playwright `page.route` after verifying `Generating...` + `Cancel` cleanly.

## 6. Open Issues
- None. Proceed to **Phase F6**: **Training (`/training`)**, **Export (`/export`)**, **Printable Summary (`/summary`)**, **Presenter Mode (`/present`)**, and `tasks.py ui2` / `ui2-dev`.
