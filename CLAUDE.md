# Parsimony: guide for Claude

An AI expense tracker and portfolio project. A user types, speaks or photographs an expense; a model
turns it into one structured JSON entry; the app shows a list, a monthly chart and a "fix this" button.
Keep it small: one user at a time, one main table, one flow: input -> JSON -> list.

## Working rules
- Plan first, then build one small step at a time.
- Keep it simple. Out of scope: budgets, recurring expenses, sharing, bank export, currency conversion,
  microservices, queues, vector DBs, agents.
- Use only `docker compose` in this folder. Never touch other containers or projects.

## Stack
- Backend: FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, Postgres 16 (SQLite only in tests)
- Frontend: React 18 + Vite + TypeScript, TanStack Router/Query, MUI, installable PWA
- AI: Gemini for text, receipt photos and voice, behind adapters. The fine-tuning experiment is in `ml/`
- Deploy: Docker Compose, Nginx, HTTPS on an existing VPS

## Layout and layering
`backend/app/`: `routers/` (HTTP only) -> `services/` (logic) -> `models/` (tables). `schemas/` holds
Pydantic types. `ai/` holds adapters behind Protocols in `ai/base.py`; services never import a
concrete AI class. All three inputs end in the same text-to-JSON parser.
Other folders: `frontend/`, `ml/` (data, training, eval), `docs/`, `deploy/`.

## Commands (run from the repo root)
- Start: `docker compose up --build -d` · Logs: `docker compose logs -f backend`
- Tests: `docker compose exec backend pytest -q`
- Lint/format: `docker compose exec backend ruff check . && docker compose exec backend ruff format .`
- New migration: `docker compose exec backend alembic revision --autogenerate -m "message"`, review the
  file, then `docker compose exec backend alembic upgrade head`
- Delete expired demo accounts: `docker compose exec -T backend python -m app.cleanup` (cron it in production)
- API lives under `/api` (health: `GET /api/health`)

## Rules
- Never commit secrets or real personal data. `.env` is git-ignored; keep `.env.example` current.
  Don't read or print `.env`.
- Demo data only: the app must never encourage uploading real receipts. Use own or made-up receipts.
- Public endpoints need limits: per-account and global daily AI-call caps, file size and type checks,
  auth rate limits.
- Describe the fine-tuned model honestly: a self-study project; report held-out test results, not
  general claims; training data is mostly synthetic and the hand-labeled test set is never trained on.
- Tests for every new service and route. Record non-obvious choices in `docs/decisions.md`.
- Small commits with clear messages.

## Frontend commands
`cd frontend && npm install && npm run dev` (proxies `/api` to localhost:8000), `npm test`, `npm run typecheck`, `npm run build`, `npm run e2e` (browser smoke tests; needs the backend running on :8000, started with `RATE_LIMIT_SCALE=1000` so repeated sign-ups are not blocked; set `PW_CHROME` to a Chrome path if you do not have Chrome installed).
All UI text lives in `frontend/src/i18n/{en,ko,uz}.ts`; add a key to `en.ts` first, the others then fail typecheck until translated. No hard-coded strings in components.

## Design
Use `useTokens()` and `DESKTOP` from `frontend/src/theme.tsx`; icons come from `components/Icon.tsx`. Tokens are described in `docs/design.md`.
