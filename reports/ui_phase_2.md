# Phase F2 Report: Frontend Scaffold, Design System, Shell & Verification (`reports/ui_phase_2.md`)

## 1. What Was Built
- **Workspace & Tooling (`frontend/`)**: React 18 + TypeScript (strict + `noUncheckedIndexedAccess`), Vite 5, Tailwind CSS, Radix UI (`dialog`, `tabs`, `tooltip`), TanStack Query + Table + Virtual, Apache ECharts, React Router v6, `openapi-typescript`, `zod`, self-hosted `@fontsource/inter` and `@fontsource/jetbrains-mono` (zero external fonts/CDNs), Vitest + Testing Library + MSW, Playwright + `@axe-core/playwright`, ESLint (0 warnings) + Prettier.
- **API Client & Types (`frontend/src/api/`)**: Generated `src/api/schema.d.ts` from `docs/openapi_v0.4.0.json`; Zod validation boundary in `src/api/zod.ts`; typed hooks for every v0.4.0 endpoint in `src/api/hooks/index.ts`; captured 37 real API JSON fixtures under `frontend/src/test/fixtures/` with MSW handlers in `src/test/msw/`.
- **Design System & Honesty Helpers (`frontend/src/design/`, `frontend/src/lib/`)**:
  - `tokens.css` & `theme.ts`: Light/Dark CSS variables, fixed Okabe-Ito model palette (identity only), A4 `@media print` stylesheet, reduced-motion media support.
  - `format.ts`, `health.ts` (`30` and `100` in Warning), `csv.ts` (`local_only` chunk exclusion + `# source_file` header), `derived.ts`.
- **Core Reusable Components (`frontend/src/components/`, `frontend/src/charts/`)**:
  - `Shell`: collapsible sidebar, dataset quick switch (`?dataset=FD001|FD003`), Ctrl+K jump palette, Glossary drawer (all 11 terms with numeric examples), `/v1/health` 15s live poller + offline banner (`python tasks.py serve`), theme toggle, global `NoticeBar` (A/B/C), and `Footer`.
  - `BaseChart` (ECharts with `ResizeObserver`, PNG export, keyboard-scrollable `"View as table"` toggle), `SourceCaption`, `IntervalValue`, `HealthBadge`, `StatusChip`, `CitationChip` + `ChunkDrawer`.
- **Verification Route (`/verification`)**: Live artifact integrity checklist (`44 / 44`), KB chunk count (`162`), saved explanations (`17`), neural training logs (`30`), OpenAPI snapshot badge, and test suite note.

## 2. Exact Commands Run
- `Set-Location frontend; npm install --no-audit --no-fund` -> exited 0 (`482 packages`)
- `Set-Location frontend; npm run gen:api` -> exited 0 (`src/api/schema.d.ts` generated)
- `.venv\Scripts\python.exe "C:\...\scratch\run_e2e.py" e2e/smoke.spec.ts` -> exited 0 (`1 passed`: `ALL CHECKS GREEN`, `44 / 44`, `162`, Notice A & Footer Notice B visible, 0 console errors, 0 serious/critical `axe` violations)
- `Set-Location frontend; npm run test; npm run typecheck; npm run lint; npm run build` -> Vitest `7 passed (2 files)`, `tsc --noEmit` 0 errors, `eslint --max-warnings=0` 0 warnings, `vite build` ~105 KB gzipped initial JS.

## 3. Acceptance Criteria (Gate F2)
| Criterion | Result | Evidence |
| --- | --- | --- |
| App boots cleanly against real FastAPI v0.4.0 | **PASS** | Playwright `smoke.spec.ts` against `uvicorn` + `vite` |
| Notices A/B visible on all required surfaces | **PASS** | `[data-notice="A"]` & `[data-footer-notice="B"]` verified in Playwright + Vitest MSW test (`A`, `B`, `C`) |
| Verification page green on real data (`44/44`, `162`) | **PASS** | `smoke.spec.ts` + `verification.test.tsx` |
| Strict `tsc --noEmit`, ESLint (0 warnings), `axe` clean | **PASS** | All checks exited 0 with zero serious/critical a11y violations |
| Production build offline & initial JS < 300 KB gzip | **PASS** | Self-hosted `@fontsource/*`, no external CDN requests |

## 4. Screenshots
- `reports/ui_screens/phase2_verification.png` (Playwright Chromium full-page capture at `1440x900`).

## 5. Deviations & Repo Notes
- Added jsdom UserAgent guard in `frontend/src/api/client.ts` before forwarding TanStack Query's `AbortSignal` to `fetch`, avoiding cross-realm `AbortSignal` mismatch between jsdom and Node `undici`/MSW during unit tests (browser sessions use native `AbortSignal` normally).
- Added `tabIndex={0}` + `role="region"` to scrollable table wrappers (`BaseChart.tsx`, `Verification.tsx`) after `@axe-core/playwright` flagged `scrollable-region-focusable`.

## 6. Open Issues
- None. Proceed to **Phase F3**: Build **Overview (`/`), Accuracy (`/accuracy`), and Uncertainty (`/uncertainty`)** with interactive ECharts visualizations and 30+ parity tests against real CSV/API values.
