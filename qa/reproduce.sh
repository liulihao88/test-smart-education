#!/bin/sh
# Run from repository root. Requires cached PostgreSQL 16 Alpine and Redis 7 images.
set -eu
docker compose -p smarteducation-qa -f compose.yaml -f qa/compose.override.yaml up -d --pull never db redis
export APP_ENV=development PUBLIC_ORIGIN=http://localhost:5173 DATABASE_URL=postgresql+asyncpg://smart:smart@127.0.0.1:55432/smart_education REDIS_URL=redis://127.0.0.1:56379/0 ENABLE_QUICK_LOGIN=true SEED_DEMO_USER=true DEMO_PASSWORD=change-this-demo-password
(cd backend && .venv/bin/alembic upgrade head && .venv/bin/python -m app.cli.seed_demo)
# Separate terminal A: cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
# Separate terminal B: cd frontend && VITE_ENABLE_QUICK_LOGIN=true npm run dev -- --host localhost
# Then: backend/.venv/bin/python qa/api_acceptance.py
# Run boundary script in a separate minute to avoid shared fixed-window rate limits:
# backend/.venv/bin/python qa/boundaries.py
