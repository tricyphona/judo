# AGENTS.md — instructions for coding agents working in this repo

## Project
Judo tournament mat-schedule app. Players look up their name and see mat + start
time; admins upload an Excel schedule; managers see their own club's players.

- Backend: FastAPI (`backend/main.py`), SQLite users (`backend/db.py`), in-memory schedule
- Frontend: Vue 3 + Vite (`frontend/`), custom history router (`frontend/src/router.js`)
- Production: single VM; nginx serves `frontend/dist` statically and proxies `/api/*`
  and `/metrics` to uvicorn on 127.0.0.1:8000. Repo is public (GPL-3.0).

## Commands
- Backend tests — must pass before committing backend changes:
  `cd backend && .venv/bin/python test_api.py`
- Frontend build: `cd frontend && npm run build`
- Dev: uvicorn on :8000 in `backend/` + `npm run dev` in `frontend/`
  (Vite proxies `/api` to :8000, so dev is same-origin)
- Validate nginx conf:
  `docker run --rm -v $PWD/deploy/nginx-judo.conf:/etc/nginx/conf.d/judo.conf:ro nginx:alpine nginx -t`

## Architecture constraints — do not break these
- **Single uvicorn worker only.** The schedule is in-memory; multiple workers would
  each hold a different schedule.
- **The schedule starts empty.** There is deliberately no demo seed. After every
  restart the admin re-uploads the Excel. Do not re-add demo data or a seed endpoint.
- **Excel layout is fixed columns**: A time, B club, D poule, F first name, G last name, H mat.
- **Auth**: JWT HS256 with `sub`/`role`/`sv` claims; admin vs manager roles;
  `session_version` revokes sessions on password reset; deleted users' tokens die immediately.
- **Rate limits**: staff login = per-IP AND per-username (5 per 5 min) — keep this
  brute-force protection. Player lookup = coarse per-IP flood cap only (120/min,
  no failure tracking, no backoff) — do not re-add a backoff ladder; it locked
  out legitimate users polling an unknown name.
- **CORS is opt-in only** (`CORS_ORIGINS` env). The frontend is same-origin in dev
  (Vite proxy) and prod (nginx). Never add wildcard CORS.
- `/metrics` requires the `x-prometheus-token` header; `/api/health` must stay minimal
  (no internal counts). Player lookup must never expose club.
- Tokens live in `sessionStorage`; no `v-html`/`innerHTML` anywhere (XSS hygiene).

## Security rules
- Never commit secrets. `.env*` is gitignored. `monitoring/prometheus.yml` locally
  contains a real token and is marked skip-worktree — do not force-add or commit it.
- Production secrets live in `/etc/judo/env` on the VM, never in the repo.
- nginx changes: always validate with `nginx -t` before reload. Remember `add_header`
  inheritance: a `location` with its own `add_header` inherits none from server level.
- Keep uvicorn bound to 127.0.0.1 and keep the nginx catch-all blocks
  (`return 444` / `ssl_reject_handshake`).
- This repo is public: no secrets, tokens, internal hostnames or personal data in
  code, docs, or commit messages.

## Style
- Match existing code style; minimal diffs; update tests and README when behavior changes.
- UI conventions: real buttons (not grey text links); forms get their own page, list
  operations stay inline; green = create, red = delete, amber = manage; back navigation
  via the fixed `PageNav` component; subtle toggles only when requested.
