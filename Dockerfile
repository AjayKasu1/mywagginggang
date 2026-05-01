# =============================================================================
# Production image — single container that serves both API and frontend.
# Stage 1 builds the React app, stage 2 packages it with the FastAPI backend.
# =============================================================================

# ---- Stage 1: build the frontend ----
FROM node:20-alpine AS frontend-build

WORKDIR /web
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY frontend/ ./
# Same-origin in production: API client uses relative paths when this is empty.
ENV VITE_API_BASE=""
RUN npm run build

# ---- Stage 2: backend + bundled static frontend ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/ ./
COPY --from=frontend-build /web/dist ./static

# Railway sets $PORT. Default to 8000 for local docker run.
ENV PORT=8000
EXPOSE 8000

# Run migrations + idempotent seed, then start uvicorn.
# `exec` so signals (SIGTERM on redeploy) reach uvicorn cleanly.
CMD ["sh", "-c", "alembic upgrade head && python -m app.db.seed && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
