# EngineIQ UI Architecture (`docs/UI_ARCHITECTURE.md`)

## Overview
EngineIQ ships two decoupled presentation layers over the shared `src/engineiq/` core:
1. **Verified fallback:** Streamlit dashboard (`src/engineiq/dashboard/`, untouched).
2. **Standalone web frontend:** React 18 + TypeScript SPA (`frontend/`) consuming FastAPI v0.4.0 (`src/engineiq/service/`).

```
frontend/ (React 18 + TS + ECharts + TanStack Query/Table/Virtual)
   ├── Read-only results & live /v1/predict + /v1/explain
   └── 3 constrained write flows (/v1/spot-check, /v1/relevance-labels, /v1/relevance/rerun)
          │
          ▼ HTTP/JSON + Zod runtime validation + ETag/Cache-Control
src/engineiq/service/ (FastAPI v0.4.0)
   ├── app.py              (v0.3.0 prediction/explain/chunks + CORS + /app SPA mount)
   ├── routes_results.py   (Section 5.2 read routes + Section 5.3 write routes)
   └── results_store.py    (Strict WHITELIST + mtime lru_cache + Pydantic extra="forbid")
```

## Key Design Invariants
- **No filesystem access in the browser:** All reads go through whitelisted IDs in `results_store.py`; path traversal is structurally impossible (`404`/`422`).
- **Contract enforcement:** `docs/openapi_v0.4.0.json` is snapshot-tested by `tests/unit/test_results_api.py`; `frontend/src/api/schema.d.ts` is generated via `openapi-typescript`, and every response is parsed with `zod` (`frontend/src/api/zod.ts`).
- **Route-level code splitting & offline bundle:** All 13 routes (`11` Parity + `/explanations/spot-check` + `/present`) use `React.lazy`, keeping initial JS ~132 KB gzipped while lazy-loading ECharts and JSZip on demand.
- **URL as state:** Dataset (`FD001`/`FD003`), model, seed, unit, label basis (`raw`/`capped`), and split sync via React Router query parameters so every view is linkable and printable.
- **Accessible visuals:** Every ECharts chart provides a `ResizeObserver`, PNG export, and an interactive `"View as table"` ARIA fallback (`BaseChart.tsx`).
