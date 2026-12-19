"""Judo tournament mat assignment API.

Players enter their name and see which mat they are expected at and when.
An admin uploads an Excel sheet with the match schedule.
"""

from __future__ import annotations

import io
import re
import secrets
import sqlite3
from datetime import datetime, time, timedelta, timezone
from time import perf_counter
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware
from openpyxl import load_workbook
import xlrd
import jwt
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

from db import create_user, delete_users, get_user, init_db, list_users, update_password, verify_user
import os

app = FastAPI(title="Judo Tournament Mats")

# ------------------------------------------------------------- prometheus

PROM_TOKEN = os.getenv("PROMETHEUS_TOKEN", "")

REQUEST_COUNT = Counter(
    "judo_http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
REQUEST_LATENCY = Histogram(
    "judo_http_request_duration_seconds", "HTTP request latency in seconds",
    ["method", "path"], buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    duration = perf_counter() - start
    labels = {
        "method": request.method,
        "path": request.url.path,
        "status": str(response.status_code),
    }
    REQUEST_COUNT.labels(**labels).inc()
    REQUEST_LATENCY.labels(method=request.method, path=request.url.path).observe(duration)
    return response


@app.get("/metrics")
def metrics(request: Request):
    if PROM_TOKEN and request.headers.get("x-prometheus-token") != PROM_TOKEN: 
        raise HTTPException(status_code=403, detail="Forbidden")
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

# CORS is only needed when the frontend is served from a different origin
# than the API. Dev is same-origin too (Vite proxies /api to the backend),
# and production is same-origin behind nginx — so no CORS middleware unless
# CORS_ORIGINS (comma-separated) is set explicitly.
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )


# ------------------------------------------------------------- admin auth
#
# Users live in SQLite (db.py): username, role, Argon2id password hash, club.
# Sessions are HS256 JWTs with a 12 h expiry carrying sub + role, signed with
# JWT_SECRET. Login is rate-limited per client IP.

init_db()  # create schema + bootstrap first admin on an empty DB

# Dev default: random per boot (tokens invalidate on restart). Set JWT_SECRET
# to a stable random value in production so tokens survive restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
TOKEN_TTL = timedelta(hours=12)

# Rate limiting on all login endpoints: failed attempts per key (endpoint +
# client IP) within a sliding window. Successful logins clear the counter, so
# legitimate use — including the player page's 30 s poll — is never blocked;
# only guessing/enumeration is slowed down.
LOGIN_WINDOW_SEC = 300
STAFF_LOGIN_MAX_ATTEMPTS = 5   # admin + manager login: per IP AND per username

# Player login: per client IP with progressive backoff — each failure doubles
# the cooldown before the next attempt is allowed (2s, 4s, 8s, ... capped at
# 5 min). Enumeration from one IP gets exponentially slower, while a single
# typo costs a legitimate player only a few seconds. Successful logins clear
# the slate, so the player page's 30 s poll is never blocked.
PLAYER_BACKOFF_BASE_SEC = 2
PLAYER_BACKOFF_MAX_SEC = 300
PLAYER_BACKOFF_WINDOW_SEC = 900  # failures older than this stop counting
login_failures: dict[str, list[float]] = {}


def _check_rate(key: str, limit: int) -> tuple[float, list[float]]:
    now = perf_counter()
    failures = [t for t in login_failures.get(key, []) if now - t < LOGIN_WINDOW_SEC]
    if len(failures) >= limit:
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in a few minutes.")
    return now, failures


def _record_failure(key: str, now: float, failures: list[float]) -> None:
    login_failures[key] = failures + [now]


def _clear_failures(key: str) -> None:
    login_failures.pop(key, None)


def _check_player_rate(key: str) -> tuple[float, list[float]]:
    """Progressive backoff: the more recent failures, the longer the cooldown."""
    now = perf_counter()
    failures = [t for t in login_failures.get(key, []) if now - t < PLAYER_BACKOFF_WINDOW_SEC]
    if failures:
        exponent = min(len(failures) - 1, 20)  # avoid huge shifts
        wait = min(PLAYER_BACKOFF_BASE_SEC * (2 ** exponent), PLAYER_BACKOFF_MAX_SEC)
        remaining = wait - (now - failures[-1])
        if remaining > 0:
            raise HTTPException(
                status_code=429,
                detail=f"Too many attempts. Try again in {int(remaining) + 1} seconds.",
            )
    return now, failures


class StaffLoginRequest(BaseModel):
    username: str
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


class CreateUserRequest(BaseModel):
    username: str
    role: str
    password: str
    club: str = ""


class DeleteUsersRequest(BaseModel):
    usernames: list[str]


class ResetPasswordRequest(BaseModel):
    username: str
    new_password: str


def _decode_token(request: Request) -> dict:
    auth = request.headers.get("authorization", "")
    token = auth.removeprefix("Bearer ").strip()
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Login required")


def require_admin(request: Request) -> dict:
    """Dependency: valid JWT with the admin role. Returns the token payload."""
    payload = _decode_token(request)
    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    user = get_user(payload["sub"])
    if user is None:
        # Deleted users' tokens stop working immediately.
        raise HTTPException(status_code=401, detail="Login required")
    if payload.get("sv", 0) != user["session_version"]:
        # Password was reset since this token was issued.
        raise HTTPException(status_code=401, detail="Session expired")
    return payload


def require_manager(request: Request) -> dict:
    """Dependency: valid JWT with the manager role. Returns the token payload."""
    payload = _decode_token(request)
    if payload.get("role") != "manager":
        raise HTTPException(status_code=403, detail="Manager role required")
    user = get_user(payload["sub"])
    if user is None:
        raise HTTPException(status_code=401, detail="Login required")
    if payload.get("sv", 0) != user["session_version"]:
        raise HTTPException(status_code=401, detail="Session expired")
    return payload


def _issue_token(user) -> str:
    now_dt = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user["username"],
            "role": user["role"],
            "sv": user["session_version"],
            "iat": now_dt,
            "exp": now_dt + TOKEN_TTL,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


@app.post("/api/admin/login")
def admin_login(req: StaffLoginRequest, request: Request):
    # Two independent keys, either may trip: per IP (blocks spraying many
    # accounts from one address) and per username (blocks brute-forcing one
    # account from many addresses). Usernames are normalized like the DB
    # lookup (case-insensitive).
    ip = request.client.host if request.client else "unknown"
    ip_key = f"staff:ip:{ip}"
    user_key = f"staff:user:{_norm(req.username)}"
    now, ip_failures = _check_rate(ip_key, STAFF_LOGIN_MAX_ATTEMPTS)
    _, user_failures = _check_rate(user_key, STAFF_LOGIN_MAX_ATTEMPTS)
    user = verify_user(req.username, req.password)
    if user is None:
        _record_failure(ip_key, now, ip_failures)
        _record_failure(user_key, now, user_failures)
        raise HTTPException(status_code=401, detail="Wrong username or password")
    _clear_failures(ip_key)
    _clear_failures(user_key)
    return {"token": _issue_token(user)}


@app.post("/api/manager/login")
def manager_login(req: StaffLoginRequest, request: Request):
    """Same credential check as admin login; the JWT carries the user's role."""
    return admin_login(req, request)


@app.get("/api/manager/players")
def manager_players(payload: dict = Depends(require_manager)):
    """Assignments of the manager's own club only (matched via users.club)."""
    user = get_user(payload["sub"])
    if user is None:
        raise HTTPException(status_code=401, detail="Login required")
    club = user["club"]
    players = [
        {"name": m.player1, "start_time": m.start_time, "mat": m.mat, "poule": m.poule}
        for m in matches
        if m.club == club
    ]
    players.sort(key=lambda p: (p["mat"], p["start_time"]))
    return {"club": club, "players": players}


@app.post("/api/admin/password")
def change_password(req: PasswordChangeRequest, payload: dict = Depends(require_admin)):
    """Change the logged-in user's password. Requires the current password;
    the new Argon2id hash is stored in SQLite. Existing JWTs stay valid until
    their expiry."""
    if verify_user(payload["sub"], req.current_password) is None:
        raise HTTPException(status_code=400, detail="Current password is wrong")
    if len(req.new_password) < 8:
        raise HTTPException(status_code=422, detail="New password must be at least 8 characters")
    update_password(payload["sub"], req.new_password)
    return {"status": "ok"}


@app.get("/api/admin/users")
def get_users(_: dict = Depends(require_admin)):
    """List all users (no password hashes). Admin only."""
    return {"users": list_users()}


@app.get("/api/admin/clubs")
def get_clubs(_: dict = Depends(require_admin)):
    """Distinct club names from the currently uploaded sheet. Admin only;
    used for the searchable club dropdown when creating users."""
    return {"clubs": sorted({m.club for m in matches if m.club})}


@app.post("/api/admin/users")
def create_user_endpoint(req: CreateUserRequest, _: dict = Depends(require_admin)):
    """Create a new admin or manager account. Admin only."""
    username = req.username.strip()
    if not username:
        raise HTTPException(status_code=422, detail="Username is required")
    if req.role not in ("admin", "manager"):
        raise HTTPException(status_code=422, detail="Role must be 'admin' or 'manager'")
    if len(req.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")
    try:
        create_user(username, req.role, req.password, req.club.strip())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")
    return {"status": "ok", "username": username}


@app.post("/api/admin/users/delete")
def delete_users_endpoint(req: DeleteUsersRequest, payload: dict = Depends(require_admin)):
    """Delete accounts by username. Admin only; you cannot delete yourself."""
    usernames = [u.strip() for u in req.usernames if u.strip()]
    if not usernames:
        raise HTTPException(status_code=422, detail="No users selected")
    if payload["sub"].lower() in {u.lower() for u in usernames}:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    deleted = delete_users(usernames)
    return {"status": "ok", "deleted": deleted}


@app.post("/api/admin/users/reset-password")
def reset_password(req: ResetPasswordRequest, payload: dict = Depends(require_admin)):
    """Admin sets a new password for another user. Revokes that user's
    existing sessions (session_version bump). Own account must use the
    change-password endpoint instead (which requires the current password)."""
    username = req.username.strip()
    if username.lower() == payload["sub"].lower():
        raise HTTPException(status_code=400, detail="Use change password for your own account")
    user = get_user(username)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if len(req.new_password) < 8:
        raise HTTPException(status_code=422, detail="New password must be at least 8 characters")
    update_password(user["username"], req.new_password, revoke=True)
    return {"status": "ok"}


# ---------------------------------------------------------------- data store

class Match(BaseModel):
    id: int
    mat: int
    start_time: datetime
    player1: str  # full name: "First Last"
    player2: str = ""  # unused in the tournament layout, kept for compatibility
    poule: str = ""  # class & poule, e.g. "A1-2"
    club: str = ""  # Naam vereniging, e.g. "AV Helvetica"


# In-memory store; replaced wholesale on each admin upload.
matches: list[Match] = []


def _seed() -> None:
    """Demo data so the app works before the admin uploads a sheet.

    8 players, one assignment each (start time, mat, class & poule).
    Times are relative to now so a tester immediately sees a passed and an
    upcoming assignment.
    """
    global matches
    players = [
        "Anna de Vries", "Sanne Jansen", "Peter Bakker", "Lars Mulder",
        "Emma Visser", "Daan Smit", "Fleur Hendriks", "Jip de Groot",
    ]
    poules = ["A1-1", "A1-2", "B1-1", "B1-2", "A2-1", "B2-1", "C1-1", "A1-3"]
    clubs = ["AV Helvetica", "AV Helvetica", "Judo Vermeend", "AV Helvetica",
             "Judo Vermeend", "Judo Vermeend", "AV Helvetica", "Judo Vermeend"]
    # Minutes from now: anna's is in the past, jip's in the future.
    offsets = [-15, 0, 15, 30, 45, 60, 75, 90]
    now = datetime.now()
    end_of_day = now.replace(hour=23, minute=59, second=0, microsecond=0)

    def at(offset: int) -> datetime:
        # Clamp to 23:59 so times never wrap past midnight and stay sortable.
        t = min(now + timedelta(minutes=offset), end_of_day)
        return t

    matches = [
        Match(
            id=i + 1,
            mat=(i % 3) + 1,
            start_time=at(off),
            player1=name,
            poule=poules[i],
            club=clubs[i],
        )
        for i, (name, off) in enumerate(zip(players, offsets))
    ]


_seed()


# ------------------------------------------------------------------- helpers

def _norm(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def _find_player(name: str) -> Optional[str]:
    """Return the canonical stored spelling of a player name, if known."""
    target = _norm(name)
    for m in matches:
        for p in (m.player1, m.player2):
            if _norm(p) == target:
                return p
    return None


class PlayerMatch(BaseModel):
    mat: int
    start_time: datetime
    poule: str = ""


def _player_matches(player: str) -> list[PlayerMatch]:
    # Note: club is deliberately NOT exposed here — the public player lookup
    # must not reveal club membership. It stays internal for manager matching.
    return sorted(
        (PlayerMatch(mat=m.mat, start_time=m.start_time, poule=m.poule)
         for m in matches if player in (m.player1, m.player2)),
        key=lambda m: m.start_time,
    )


def _parse_time(value) -> datetime:
    """Parse a start time from Excel into today's date + that time-of-day.

    Handles datetime/time cells (xlrd/openpyxl may return the 1899/1900 epoch
    date), Excel serial times (float fraction of a day) and "HH:MM" strings.
    """
    today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
    if isinstance(value, datetime):
        return today + timedelta(hours=value.hour, minutes=value.minute, seconds=value.second)
    if isinstance(value, time):
        return today + timedelta(hours=value.hour, minutes=value.minute, seconds=value.second)
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= float(value) < 1:
        return today + timedelta(days=float(value))  # Excel serial time
    text = str(value).strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            t = datetime.strptime(text, fmt)
            return today + timedelta(hours=t.hour, minutes=t.minute, seconds=t.second)
        except ValueError:
            continue
    raise ValueError(f"cannot parse time: {value!r}")


def _parse_mat(value) -> int:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"cannot parse mat: {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    text = str(value).strip()
    digits = re.sub(r"[^0-9]", "", text)
    if not digits:
        raise ValueError(f"cannot parse mat: {value!r}")
    return int(digits)


# ------------------------------------------------------------------ endpoints

class PlayerLoginRequest(BaseModel):
    name: str


class LoginResponse(BaseModel):
    player: str
    matches: list[PlayerMatch]


@app.get("/api/health")
def health():
    return {"status": "ok", "matches": len(matches)}


@app.post("/api/login", response_model=LoginResponse)
def login(req: PlayerLoginRequest, request: Request):
    key = f"player:{request.client.host if request.client else 'unknown'}"
    now, failures = _check_player_rate(key)
    player = _find_player(req.name)
    if player is None:
        _record_failure(key, now, failures)
        raise HTTPException(status_code=404, detail="Player not found")
    _clear_failures(key)
    return LoginResponse(player=player, matches=_player_matches(player))


@app.post("/api/admin/seed")
def reseed(_: dict = Depends(require_admin)):
    _seed()
    return {"status": "ok", "matches": len(matches)}


# Tournament Excel layout (fixed column positions, 0-indexed):
COL_TIME = 0   # A: Starttijd wedstrijd
COL_CLUB = 1   # B: Naam vereniging (used later to match managers to players)
COL_POULE = 3  # D: Klasse - poule (e.g. "A1-2")
COL_FIRST = 5  # F: First name
COL_LAST = 6   # G: Lastname
COL_MAT = 7    # H: mat number


def _cell(row: list, idx: int):
    return row[idx] if idx < len(row) else None


def _read_rows(content: bytes, filename: str) -> list[list]:
    """Read the first sheet of an .xls (xlrd) or .xlsx/.xlsm (openpyxl) file."""
    if filename.lower().endswith(".xls"):
        book = xlrd.open_workbook(file_contents=content)
        sheet = book.sheet_by_index(0)
        rows = []
        for r in range(sheet.nrows):
            row = []
            for c in range(sheet.ncols):
                cell = sheet.cell(r, c)
                if cell.ctype == xlrd.XL_CELL_DATE:
                    row.append(xlrd.xldate_as_datetime(cell.value, book.datemode))
                elif cell.ctype == xlrd.XL_CELL_NUMBER:
                    v = cell.value
                    row.append(int(v) if float(v).is_integer() else v)
                else:
                    row.append(cell.value)
            rows.append(row)
        return rows
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    return [list(r) for r in wb.active.iter_rows(values_only=True)]


@app.post("/api/admin/upload")
async def upload_sheet(file: UploadFile = File(...), _: dict = Depends(require_admin)):
    """Admin uploads the tournament sheet (.xls or .xlsx) with fixed columns:
    A start time, B club (Naam vereniging), D class & poule, F first name,
    G last name, H mat number. The player's name becomes "First Last".
    A header row is skipped when its time cell doesn't parse; any other bad
    row is rejected with 422.
    """
    if not file.filename or not file.filename.lower().endswith((".xls", ".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Upload an .xls or .xlsx file")

    content = await file.read()
    try:
        rows = _read_rows(content, file.filename)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read Excel file")
    if not rows:
        raise HTTPException(status_code=400, detail="Excel file is empty")

    global matches
    new_matches: list[Match] = []
    for i, row in enumerate(rows):
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue
        first = str(_cell(row, COL_FIRST) or "").strip()
        last = str(_cell(row, COL_LAST) or "").strip()
        name = f"{first} {last}".strip()
        if not name:
            continue
        try:
            start = _parse_time(_cell(row, COL_TIME))
            mat = _parse_mat(_cell(row, COL_MAT))
        except ValueError as exc:
            if i == 0:
                continue  # header row
            raise HTTPException(status_code=422, detail=f"Bad row {i + 1}: {exc}")
        poule = str(_cell(row, COL_POULE) or "").strip()
        club = str(_cell(row, COL_CLUB) or "").strip()
        new_matches.append(Match(
            id=len(new_matches) + 1, mat=mat, start_time=start,
            player1=name, poule=poule, club=club,
        ))

    if not new_matches:
        raise HTTPException(status_code=400, detail="No player rows found in sheet")

    matches = new_matches
    return {"status": "ok", "matches": len(matches)}
