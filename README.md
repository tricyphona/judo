# Judo Tournament — Mat Schedule

Small app for a judo tournament: players open the site, enter their name, and
see at which mat they are expected and at what time. An admin uploads an Excel
sheet with the full schedule.

- **Backend:** FastAPI (`backend/main.py`), in-memory store, Excel upload via openpyxl
- **Frontend:** Vue 3 + Vite (`frontend/`), single page: name login → personal schedule

## Install from scratch

You need three free programs installed once: **Python**, **Node.js**, and **uv**.
Everything after that is copy-paste commands. Works on Windows, macOS and Linux.

**1. Install the prerequisites (once per computer)**

| Program | Where | Notes |
|---|---|---|
| Python 3.11 or newer | https://www.python.org/downloads/ | On Windows, tick **"Add Python to PATH"** during install |
| Node.js (LTS) | https://nodejs.org/ | Just take the LTS installer, all defaults are fine |
| uv | https://docs.astral.sh/uv/getting-started/installation/ | On Windows PowerShell: `powershell -c "irm https://astral.sh/uv/install.ps1 \| iex"` |

Open a terminal to check they work (press Win+R, type `cmd`, Enter — or Terminal on macOS/Linux):

```bash
python --version     # should print 3.11 or higher
node --version       # should print v18 or higher
uv --version         # should print a version number
```

**2. Get the project (no git needed — download a ZIP)**

1. Open https://github.com/tricyphona/judo in a browser.
2. Click the green **Code** button, then **Download ZIP**.
3. Unzip the downloaded file and open the `judo` folder inside it.

Or, as a direct link: https://github.com/tricyphona/judo/archive/refs/heads/main.zip

If you do have git installed, this is equivalent:

```bash
git clone https://github.com/tricyphona/judo judo
```

Either way, afterwards open a terminal in the `judo` folder (the one containing `backend/` and `frontend/`). On Windows: right-click inside the folder → "Open in Terminal".

**3. Install the backend dependencies**

```bash
cd backend
uv venv .venv
uv pip install --python .venv/bin/python fastapi "uvicorn[standard]" python-multipart openpyxl
```

On Windows the last line's `.venv/bin/python` becomes `.venv\Scripts\python.exe`.
(No `uv`? Use pip instead: `python -m venv .venv` then `.venv/bin/python -m pip install fastapi "uvicorn[standard]" python-multipart openpyxl`.)

**4. Install the frontend dependencies**

```bash
cd ../frontend
npm install
```

**5. Start both servers — two terminals**

Terminal 1 (backend, keep it open):

```bash
cd backend
.venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Terminal 2 (frontend, keep it open):

```bash
cd frontend
npm run dev
```

**6. Open the website**

Go to **http://localhost:5173** in a browser and log in with a demo name, e.g. `Anna de Vries`.

**7. (Admin) upload the real Excel schedule**

```bash
curl -F "file=@backend/sample_schedule.xlsx" http://localhost:8000/api/admin/upload
```

or upload any `.xls`/`.xlsx` via the upload form at **http://localhost:8000/docs** (POST `/api/admin/upload` → "Try it out").

**Troubleshooting**

- `port 8000 already in use` → something is already running there; either use it, or stop the other program.
- `python is not recognized` (Windows) → reinstall Python and tick "Add Python to PATH".
- Commands fail with `cd backend` → you are not in the unzipped/cloned `judo` folder; navigate there first.
- To stop the servers, close both terminal windows (or press Ctrl+C in each).

## Run it

Backend (port 8000):

```bash
cd backend
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python fastapi 'uvicorn[standard]' python-multipart openpyxl
.venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Frontend (port 5173, proxies `/api` to the backend):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and log in with a name, e.g. `Anna de Vries`
(demo data is seeded automatically; `POST /api/admin/seed` restores it).

## Admin: upload the schedule

`POST /api/admin/upload` with an `.xls` or `.xlsx` file (multipart form field `file`).
First sheet, fixed column positions (a header row is skipped automatically):

| A: Starttijd | B: Naam vereniging | D: Klasse - poule | F: First name | G: Lastname | H: Mat |
|---|---|---|---|---|---|
| 09:00 | AV Helvetica | A1-1 | Anna | de Vries | 1 |

The player's name becomes `First Last`; the club (column B) is stored per
player for the future team-manager matching. Times may be `09:00`, `09:00:00`
or Excel time cells; mats may be `1` or `Mat 1`.

See `backend/sample_schedule.xlsx` for a ready-to-upload example:

```bash
curl -F "file=@backend/sample_schedule.xlsx" http://localhost:8000/api/admin/upload
```

The upload replaces the current schedule. Each player has one assignment:
start time, mat and class & poule.

**Admin login required.** Uploading (and reseeding) needs a bearer token from
`POST /api/admin/login` with `{username, password}`. Auth is production-style:

- Users live in **SQLite** (`backend/judo.db`, path via `JUDO_DB`, gitignored):
  `users(id, username, role, password_hash, club)`. The same DB can later hold
  match results. Passwords are **Argon2id hashes** (salt included), never plaintext.
- On an empty DB the first admin is bootstrapped **only if `ADMIN_PASSWORD` is
  explicitly set** (username via `ADMIN_USERNAME`, default `admin`) — there is
  no default password, so a fresh deployment never gets a known-credential
  account. Without it, the backend prints a warning and you create the first
  user with `backend/create_user.py <username> <admin|manager> [password] [club]`
  (the role is required — no default, so nothing is created by accident).
- Sessions are **JWTs (HS256) with a 12 h expiry** carrying `sub` + `role`,
  signed with `JWT_SECRET`. Dev default: a random secret per boot; set a stable
  random `JWT_SECRET` in production. Admin endpoints require `role == "admin"`.
- Login is **rate-limited on all login endpoints** (player name lookup, admin,
  manager): failed attempts per IP in a sliding 5-minute window — 10 for player
  lookups, 5 for staff logins — then 429. Successful logins clear the counter,
  so legitimate use (including the player page's 30 s poll) is never blocked;
  only guessing/enumeration is slowed.
- **Change password**: logged-in users can change their own password on the
  `/admin` page (`POST /api/admin/password`, requires the current password,
  min. 8 characters); the new hash is stored in SQLite. Existing JWTs stay
  valid until their expiry.

In the frontend, the admin page lives at **`/admin`** (e.g. http://localhost:5173/admin);
the player page stays at `/`. The token is kept in `sessionStorage` for the
browser session. Team manager login (viewing their players) is planned but not
implemented yet; judoka just use their name.

**Manager page (`/manager`)**: managers log in with their own account (create
them via `/admin/users` or `create_user.py`, with `club` set to the club name
used in column B of the Excel). They see an overview of their own club's
players — mat, start time, name, poule — with sort (mat/time), mat filter and
name search, passed assignments greyed out. Data refreshes every 30 s and on
tab focus.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | service status |
| POST | `/api/login` | body `{"name": "..."}` → player + eigen wedstrijden (alleen mat + tijd + poule, geen club; 404 bij onbekende naam, case-insensitive; rate-limited) |
| POST | `/api/admin/upload` | upload `.xls`/`.xlsx` schedule (admin) |
| POST | `/api/admin/seed` | restore demo data (admin) |
| POST | `/api/admin/login` | `{username, password}` → JWT (admin or manager) |
| POST | `/api/admin/password` | change own password (logged-in) |
| GET | `/api/admin/users` | list users, no hashes (admin) |
| POST | `/api/admin/users` | create admin/manager account (admin) — also via the `/admin/users` page |
| POST | `/api/admin/users/delete` | delete accounts by username (admin; self-delete blocked) |
| POST | `/api/manager/login` | `{username, password}` → JWT (same check as admin login) |
| GET | `/api/manager/players` | assignments of the manager's own club (manager) — powers the `/manager` page |

## Tests

```bash
cd backend && .venv/bin/python test_api.py
```

## Monitoring (Prometheus + Grafana)

The backend exposes Prometheus metrics at **http://localhost:8000/metrics**:

- `judo_http_requests_total` — request count by method, path, status code
- `judo_http_request_duration_seconds` — latency histogram by method, path
- plus the standard process metrics (CPU, memory, ...) from `prometheus-client`

To run the monitoring stack (needs Docker):

```bash
cd monitoring
docker compose up -d
```

- Prometheus UI: http://localhost:9090 (scrapes the backend every 15 s)
- Grafana: http://localhost:3000 (login `admin` / `admin`, Prometheus datasource is pre-provisioned)

Useful starter queries in Grafana: `rate(judo_http_requests_total[1m])` for requests/sec,
`histogram_quantile(0.95, rate(judo_http_request_duration_seconds_bucket[5m]))` for p95 latency.

## Future ideas (not built yet)

- Floor-plan view of the mats with the player's own mat highlighted
- Optional phone timer counting down to their next match
- Real authentication instead of name lookup
