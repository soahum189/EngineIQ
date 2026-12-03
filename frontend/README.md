# EngineIQ Web Frontend (`frontend/`)

Standalone React 18 + TypeScript + Vite + Apache ECharts research workbench for EngineIQ, backed by FastAPI Results API v0.4.0.

All fonts (`@fontsource/inter`, `@fontsource/jetbrains-mono`) and dependencies are bundled locally — **zero external CDN calls or internet access required**.

## Run on Windows (`cmd`)

```bat
cd C:\Users\<you>\OneDrive\Desktop\engineiq
.venv\Scripts\activate.bat
set PYTHONUTF8=1

:: 1. Install dependencies & build static bundle (first time only)
cd frontend && npm install && npm run build && cd ..

:: 2. Serve API v0.4.0 + built frontend at http://127.0.0.1:8000/app
python tasks.py ui2
```

For hot-reload development (two terminals):

```bat
:: Terminal 1 (API)
python tasks.py serve

:: Terminal 2 (Vite dev server at http://127.0.0.1:5173)
python tasks.py ui2-dev
```

(Optional Terminal 3 for uncached live explanations: `ollama serve`.)

Existing fallback dashboard remains untouched: `python tasks.py dashboard`.

## Useful Commands (inside `frontend/`)

- `npm run gen:api` — regenerate `src/api/schema.d.ts` from `../docs/openapi_v0.4.0.json`
- `npm run typecheck` — strict TypeScript check (`tsc --noEmit`)
- `npm run lint` — ESLint check (`--max-warnings=0`)
- `npm run test` — Vitest unit, parity & MSW component suite
- `npm run test:e2e` — Playwright + `@axe-core/playwright` browser tests (requires API + Vite running)
