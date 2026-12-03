# Phase F4 Report: Attribution & Retrieval/KB (`reports/ui_phase_4.md`)

## 1. What Was Built
- **`frontend/src/pages/Attribution.tsx` (`/attribution`)**:
  - Dataset / model / 5-seed mean or single-seed / local-example controls synced via URL parameters.
  - Global permutation importance horizontal bar chart (top 12 features) and `sensor × model` ECharts heatmap.
  - Cross-model & cross-seed Kendall tau + top-5 overlap stability table with explicit deterministic LightGBM note (`1.000` by construction).
  - Component-level permutation roll-up chart guarded by the unreviewed-map warning calling out low-confidence sensors `s6, s10, s12, s15, s17` and prohibiting causal combustor claims.
  - Local occlusion diverging bar chart translating `delta_cycles` sign into plain words (`pushing RUL up/down by N cycles`).
  - Full sensor reference + fleet trend table (`rising`, `falling`, `mixed / bimodal`, Spearman vs RUL).
- **`frontend/src/pages/Retrieval.tsx` (`/retrieval`)**:
  - KB summary cards (`13` docs, `162` chunks = `135` shareable + `27` local-only, token min/median/max, `20` draft gold questions / `0` human-verified) and document license table with `local only` amber badges.
  - `@tanstack/react-virtual` chunk browser filtering instantaneously by text/sensor, document, component, and fault mode, with click-to-open `ChunkDrawer` (`local_only` badge) and **"Export Shareable Chunks CSV"** (`toShareableCsv` strictly omitting all `27` local-only chunks and embedding the source path).
  - BM25 / Dense / RRF benchmark grouped bar chart + paired bootstrap table (`verdict`: no paired interval excludes zero) and 24-example retrieval inspector with clickable `CitationChip`s.

## 2. Exact Commands Run
- `Set-Location frontend; npm run test; npm run typecheck; npm run lint` -> Vitest `4 passed (12 tests)`, `tsc --noEmit` 0 errors, `eslint --max-warnings=0` 0 warnings.
- `.venv\Scripts\python.exe "C:\...\scratch\run_e2e.py" e2e/phase4.spec.ts` -> exited 0 (`2 passed (9.3s)`: verified `ChunkDrawer`, verified shareable CSV export excluded `27` local-only chunks, 0 console errors, 0 serious/critical `axe` violations).

## 3. Acceptance Criteria (Gate F4)
| Criterion | Result | Evidence |
| --- | --- | --- |
| Attribution charts, unreviewed component warning, and occlusion sign words render cleanly | **PASS** | `phase4.test.tsx` + `phase4.spec.ts` |
| Virtualized ChunkDrawer opens cleanly and marks `local_only` chunks | **PASS** | `phase4.spec.ts` (`getByRole('dialog')`) |
| Exports exclude all 27 local-only chunks and embed source path | **PASS** | `phase4.spec.ts` download verified + `core.test.ts` (`toShareableCsv`) |

## 4. Screenshots
- `reports/ui_screens/phase4_attribution.png`
- `reports/ui_screens/phase4_retrieval.png`

## 5. Deviations & Repo Notes
- Also added explicit `r.dataset === dataset` filter inside `Accuracy.tsx` pairwise table so MSW single-fixture responses never duplicate dataset rows.

## 6. Open Issues
- None. Proceed to **Phase F5**: **Explanations (`/explanations`)**, **Spot-check (`/explanations/spot-check`)**, and **Relevance (`/relevance`)**.
