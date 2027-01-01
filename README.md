# Judo Tournament — Mat Schedule

Small app for a judo tournament: players open the site, enter their name, and
see at which mat they are expected and at what time. An admin uploads an Excel
sheet with the full schedule.

- **Backend:** FastAPI (`backend/main.py`), SQLite store for users and schedule entries, in-memory rate limits, Excel upload via openpyxl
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

**6. Create the first admin and upload the schedule**

A fresh database starts empty — there is no demo data. Uploaded schedules persist
across restarts. From the project folder:

```bash
cd backend
.venv/bin/python create_user.py admin admin   # prompts for a password (hidden)
```

Then log in at **http://localhost:5173/admin** and upload
`backend/sample_schedule.xlsx` via the upload form.

**7. Open the website**

Go to **http://localhost:5173** and look up a player from the uploaded sheet
(e.g. `Anna de Vries`, who is in the sample sheet).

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

Open http://localhost:5173. A fresh database starts empty — upload a sheet via
the admin page first (see below), then look up players by name. Later restarts
retain the uploaded schedule.

### Language selection

The header includes **NL** and **EN** buttons. Dutch is the default; the selected
language is stored in browser `localStorage` under `judo_locale` and applied to
the UI, page title, and displayed API error messages immediately. The preference
is per browser and does not change API data or account roles.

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

**Admin login required.** Uploading needs a bearer token from
`POST /api/admin/login` with `{username, password}`. Auth is production-style:

- Users and tournament schedule entries live in **SQLite**
  (`backend/judo.db`, path via `JUDO_DB`, gitignored). Each schedule row stores
  one `player_name`, plus its time, mat, poule, and club. Passwords are
  **Argon2id hashes** (salt included), never plaintext. Schedule uploads replace
  the existing entries atomically, and schedules survive restarts. On startup,
  the legacy `matches` table is migrated automatically to `schedule_entries`:
  `player1` becomes `player_name` and the unused `player2` column is removed.
  Rate-limit counters are held in process memory instead (see below).
- On an empty DB the first admin is bootstrapped **only if `ADMIN_PASSWORD` is
  explicitly set** (username via `ADMIN_USERNAME`, default `admin`) — there is
  no default password, so a fresh deployment never gets a known-credential
  account. Without it, the backend prints a warning and you create the first
  user with `backend/create_user.py <username> <admin|manager> [password] [club]`
  (the role is required — no default, so nothing is created by accident).
- Sessions are **JWTs (HS256) with a 12 h expiry** carrying `sub` + `role`,
  signed with `JWT_SECRET`. Dev default: a random secret per boot; set a stable
  random `JWT_SECRET` in production. Admin endpoints require `role == "admin"`.
- Login is **rate-limited on all login endpoints**. The counters live in
  process memory, so the backend runs **exactly one uvicorn worker** (more
  workers would each get their own counters and multiply the limits) and the
  counters reset on restart. Staff logins (admin/manager): 5 failed
  attempts per 5 minutes, counted on **two independent keys — per IP and per
  username** — either one tripping blocks the attempt (blocks both password
  spraying from one IP and brute-forcing one account from many IPs). Player name
  lookup: a coarse per-IP **flood cap** only (120 requests/minute, no failure
  tracking, no backoff) — legitimate use, including the player page's 30 s poll,
  never comes close; only request floods are slowed.
- **Change password**: logged-in admins and managers can change their own
  password on `/admin/password` or `/manager/password` (`POST
  /api/admin/password` or `POST /api/manager/password`, requires the current
  password, min. 8 characters); the new hash is stored in SQLite. This bumps
  `session_version`, revoking **all existing JWTs for that user**, including
  the current browser token. The frontend returns to the login page so the
  user can authenticate again with the new password.
- **Admin password reset**: on `/admin/users`, each row has a **Reset password**
  action (`POST /api/admin/users/reset-password`). This bumps the user's
  `session_version`, which is embedded in the JWT (`sv` claim) — so the
  target's existing sessions are revoked immediately. Resetting your own
  account via this route is blocked; use change-password instead.

In the frontend, the admin page lives at **`/admin`** (e.g. http://localhost:5173/admin);
the player page stays at `/`. The token is kept in `sessionStorage` for the
browser session. Team manager login (viewing their players) is planned but not
implemented yet; judoka just use their name.

**Manager page (`/manager`)**: managers log in with their own account (create
them via `/admin/users` or `create_user.py`, with `club` set to the club name
used in column B of the Excel). They see an overview of their own club's
players — mat, start time, name, poule — with sort (mat/time), mat filter and
name search, passed assignments greyed out. Data refreshes every 30 s and on
tab focus. Managers can change their own password via **Change password** on
`/manager/password`.

### Bulk-create manager accounts

`backend/create_users.py` creates managers through the same API as the admin
UI. Save the accounts locally as `backend/users.csv` with exactly these headers:

```csv
club,username,password
Example Club,manager1,replace-with-a-secret
```

The CSV contains plaintext passwords and is gitignored; do not commit or share
it. Validate it without making network requests, then explicitly apply it:

```bash
cd backend
.venv/bin/python create_users.py --base-url https://judo.example.org users.csv
.venv/bin/python create_users.py --base-url https://judo.example.org --apply users.csv
```

The apply command prompts for the admin username and password, logs in via
`/api/admin/login`, and creates each manager via `/api/admin/users`. It stops on
the first error; accounts already created remain in place. HTTPS is required
except for localhost.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | service status |
| POST | `/api/login` | body `{"name": "..."}` → player + eigen wedstrijden (alleen mat + tijd + poule, geen club; 404 bij onbekende naam, case-insensitive; rate-limited) |
| POST | `/api/admin/upload` | upload `.xls`/`.xlsx` schedule (admin) |
| POST | `/api/admin/login` | `{username, password}` → JWT (admin or manager) |
| POST | `/api/admin/password` | change own password (logged-in) |
| GET | `/api/admin/users` | list users, no hashes (admin) |
| GET | `/api/admin/clubs` | distinct clubs from the uploaded sheet (admin) — feeds the club search dropdown on `/admin/users/new` |
| POST | `/api/admin/users` | create admin/manager account (admin) — also via the `/admin/users` page |
| POST | `/api/admin/users/delete` | delete accounts by username (admin; self-delete blocked) |
| POST | `/api/admin/users/reset-password` | admin sets a new password for another user; revokes their sessions |
| POST | `/api/manager/login` | `{username, password}` → JWT (same check as admin login) |
| POST | `/api/manager/password` | change own password (logged-in manager; current password required) |
| GET | `/api/manager/players` | assignments of the manager's own club (manager) — powers the `/manager` page |

## Production deployment (Hetzner VM + nginx + certbot)

Target: `judo.example.org` (placeholder — replace with your own domain) on a Hetzner VM. nginx serves the built frontend
statically and proxies `/api/*` and `/metrics` to uvicorn on `127.0.0.1:8000`.
Ready-to-use configs: `deploy/nginx-judo.conf`, `deploy/judo.service`,
`deploy/env.example`. The admin uploads the Excel themselves via `/admin`.

1. **VM basics**: DNS A record `judo.example.org` → VM IP. Firewall allows
   22, 80, 443 only. Create a `judo` service user and directories:
   ```bash
   sudo useradd --system --home /opt/judo --shell /usr/sbin/nologin judo
   sudo mkdir -p /opt/judo /var/lib/judo /var/www/judo /etc/judo
   sudo chown -R judo:judo /opt/judo /var/lib/judo
   ```
2. **Install the app** (as your SSH user, then hand ownership to `judo`):
   ```bash
   sudo git clone <repo-url> /opt/judo   # or scp the project over
   cd /opt/judo/backend
   sudo -u judo uv venv .venv --python 3.12
   sudo -u judo uv pip install --python .venv/bin/python fastapi 'uvicorn[standard]' \
       python-multipart openpyxl xlrd PyJWT 'pwdlib[argon2]' prometheus-client
   cd /opt/judo/frontend && npm ci && npm run build
   sudo cp -r /opt/judo/frontend/dist /var/www/judo/   # -> /var/www/judo/dist (nginx root)
   sudo chown -R judo:judo /opt/judo
   ```
3. **Secrets** (`/etc/judo/env`, from `deploy/env.example`):
   ```bash
   sudo cp deploy/env.example /etc/judo/env
   sudo chmod 600 /etc/judo/env
   # edit: JWT_SECRET and PROMETHEUS_TOKEN = $(openssl rand -hex 32)
   # first boot only: set ADMIN_PASSWORD to bootstrap the admin account
   ```
4. **Backend service**:
   ```bash
   sudo cp deploy/judo.service /etc/systemd/system/judo.service
   sudo systemctl daemon-reload && sudo systemctl enable --now judo
   sudo systemctl status judo
   ```
   The service runs a single uvicorn worker: rate-limit counters are
   process-local, so extra workers would multiply the limits. The tournament
   schedule is stored in SQLite and survives restarts; the rate-limit
   counters reset on restart. `--proxy-headers --forwarded-allow-ips=127.0.0.1`
   makes rate limiting see real client IPs. The SQLite directory must be
   writable by `judo`.
5. **nginx + TLS**:
   ```bash
   sudo cp deploy/nginx-judo.conf /etc/nginx/sites-available/judo
   sudo ln -s /etc/nginx/sites-available/judo /etc/nginx/sites-enabled/judo
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d judo.example.org   # TLS + auto-renewal
   ```
   The config ships with HSTS, `server_tokens off`, catch-all blocks that
   refuse bare-IP/foreign-Host traffic, and security headers
   (repeated inside `location /assets/` — an nginx `add_header` inheritance
   trap). After certbot splits the file into port-80/443 blocks, keep those
   directives in the 443 block. `frontend/public/.well-known/security.txt`
   is published at `/.well-known/security.txt`; refresh its `Expires` yearly.
6. **First login**: browse to `https://judo.example.org/admin`, log in with the
   bootstrapped admin, create your users via **Manage users**, upload the Excel
   yourself. Then remove `ADMIN_PASSWORD` from `/etc/judo/env` and restart:
   `sudo systemctl restart judo`. When upgrading from the old in-memory version,
   upload the Excel once after the first restart: the old process-local schedule
   cannot be migrated. Subsequent restarts retain the uploaded schedule.
7. **Home monitoring**: Prometheus scrapes `https://judo.example.org/metrics`
   with header `x-prometheus-token: <PROMETHEUS_TOKEN>` (required in production):
   ```yaml
   - job_name: judo-backend
     scheme: https
     http_headers:
       x-prometheus-token:
         secrets: ['<PROMETHEUS_TOKEN>']
     static_configs:
       - targets: ['judo.example.org']
   ```

## Tests

```bash
cd backend
.venv/bin/python test_api.py
.venv/bin/python test_db_migration.py
```

### Postman / Newman

Import `postman/judo-api.postman_collection.json` and
`postman/judo-local.postman_environment.json`. The 29 requests cover health,
authentication, schedule upload and lookup, manager workflows, cleanup, and
metrics.

**Use only a disposable local backend.** The upload replaces the complete
schedule, and the manager workflow creates and deletes a temporary user. Do not
run the collection against production.

With the local backend running, execute from the repository root:

```bash
npx --yes newman run postman/judo-api.postman_collection.json \
  --environment postman/judo-local.postman_environment.json \
  --env-var "adminPassword=your-local-admin-password"
```

Also set `prometheusToken` with `--env-var` when metrics authentication is
enabled. `excelFilePath` defaults to `backend/sample_schedule.xlsx`; in Postman,
attach/select the Excel file if the relative path does not resolve. Rate-limit
exhaustion and successful admin password changes are intentionally omitted to
avoid lockouts and changing the admin credentials.

## Monitoring (Prometheus + Grafana)

The backend exposes Prometheus metrics at **http://localhost:8000/metrics**:

- `judo_http_requests_total` — request count by method, path, status code
- `judo_http_request_duration_seconds` — latency histogram by method, path
- plus the standard process metrics (CPU, memory, ...) from `prometheus-client`
  (single-process default registry, matching the single-worker service)

To run the monitoring stack (needs Docker):

```bash
cd monitoring
docker compose up -d
```

- Prometheus UI: http://localhost:9090 (scrapes the backend every 15 s)
- Grafana: http://localhost:3000 (login `admin` with the password from `monitoring/.env` — `GRAFANA_ADMIN_PASSWORD`; Prometheus datasource is pre-provisioned). Both UIs bind to localhost only.

Useful starter queries in Grafana: `rate(judo_http_requests_total[1m])` for requests/sec,
`histogram_quantile(0.95, rate(judo_http_request_duration_seconds_bucket[5m]))` for p95 latency.

## Future ideas (not built yet)

- Optional phone timer counting down to their next match
