# Multi-stage production Dockerfile for EngineIQ (FastAPI API + React SPA)

FROM node:20-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    ENGINEIQ_ROOT=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install lightweight runtime dependencies for the FastAPI service + results API
# (omits multi-GB torch/CUDA/sentence-transformers; precomputed artifacts & cache serve the UI).
RUN pip install --no-cache-dir \
    "fastapi>=0.115,<1" \
    "uvicorn[standard]>=0.30,<1" \
    "pydantic>=2,<3" \
    "numpy>=2,<3" \
    "pandas>=2,<4" \
    "scipy>=1.13,<2" \
    "pyyaml>=6,<7" \
    "rank_bm25>=0.2,<1" \
    "httpx>=0.27,<1"

COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir --no-deps -e .

# Committed evaluation artifacts, configs, prompts, docs, and public/authored KB chunks
COPY configs/ ./configs/
COPY prompts/ ./prompts/
COPY results/ ./results/
COPY LIMITATIONS.md RESULTS.md ./
COPY data/knowledge_base/SOURCES.md data/knowledge_base/relevance_labels.csv data/knowledge_base/gold_retrieval.jsonl ./data/knowledge_base/
COPY data/knowledge_base/authored/ ./data/knowledge_base/authored/
COPY data/knowledge_base/processed/chunks.jsonl ./data/knowledge_base/processed/chunks.jsonl

# Pre-built React 18 SPA served by FastAPI under /app/ (and redirected from /)
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

EXPOSE 8000

CMD ["sh", "-c", "uvicorn engineiq.service.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
