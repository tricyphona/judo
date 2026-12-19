"""Judo tournament mat assignment API.

Players enter their name and see which mat they are expected at and when.
An admin uploads an Excel sheet with the match schedule.
"""

from __future__ import annotations

import io
import re
import secrets
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from time import perf_counter
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware
from openpyxl import load_workbook
import xlrd
import jwt
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from pwdlib import PasswordHash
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev: Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------- admin auth
#
# Passwords are stored as Argon2id hashes (salt embedded in the hash string),
# never plaintext. Sessions are HS256 JWTs with a 12 h expiry, signed with
# JWT_SECRET. Login is rate-limited per client IP.

password_hasher = PasswordHash.recommended()  # Argon2id

DEV_ADMIN_PASSWORD = "judo-admin"  # only used when no hash is configured

# Current password hash: local file wins (set by "change password"), then the
# ADMIN_PASSWORD_HASH env var, then the dev fallback. The file path is
# configurable so tests can use a temporary file.
PASSWORD_HASH_FILE = Path(
    os.getenv("ADMIN_HASH_FILE", str(Path(__file__).parent / ".admin_password_hash"))
)


def _load_password_hash() -> str:
    if PASSWORD_HASH_FILE.exists():
        return PASSWORD_HASH_FILE.read_text().strip()
    return os.getenv("ADMIN_PASSWORD_HASH") or password_hasher.hash(DEV_ADMIN_PASSWORD)


ADMIN_PASSWORD_HASH = _load_password_hash()

# Dev default: random per boot (tokens invalidate on restart). Set JWT_SECRET
# to a stable random value in production so tokens survive restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
TOKEN_TTL = timedelta(hours=12)

# Rate limiting: max 5 failed logins per 5 minutes per client IP.
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SEC = 300
login_failures: dict[str, list[float]] = {}


class AdminLoginRequest(BaseModel):
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


def require_admin(request: Request) -> None:
    auth = request.headers.get("authorization", "")
    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Admin login required")
    if payload.get("sub") != "admin":
        raise HTTPException(status_code=401, detail="Admin login required")


@app.post("/api/admin/login")
def admin_login(req: AdminLoginRequest, request: Request):
    ip = request.client.host if request.client else "unknown"
    now = perf_counter()
    failures = [t for t in login_failures.get(ip, []) if now - t < LOGIN_WINDOW_SEC]
    if len(failures) >= LOGIN_MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in a few minutes.")
    if not password_hasher.verify(req.password, ADMIN_PASSWORD_HASH):
        login_failures[ip] = failures + [now]
        raise HTTPException(status_code=401, detail="Wrong password")
    login_failures.pop(ip, None)
    now_dt = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": "admin", "iat": now_dt, "exp": now_dt + TOKEN_TTL},
        JWT_SECRET,
        algorithm="HS256",
    )
    return {"token": token}


@app.post("/api/admin/password")
def change_password(req: PasswordChangeRequest, _: None = Depends(require_admin)):
    """Change the admin password. Requires a valid session + the current
    password. The new Argon2id hash is persisted to PASSWORD_HASH_FILE so it
    survives restarts; existing JWTs stay valid until their expiry."""
    global ADMIN_PASSWORD_HASH
    if not password_hasher.verify(req.current_password, ADMIN_PASSWORD_HASH):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    if len(req.new_password) < 8:
        raise HTTPException(status_code=422, detail="New password must be at least 8 characters")
    ADMIN_PASSWORD_HASH = password_hasher.hash(req.new_password)
    tmp = PASSWORD_HASH_FILE.with_suffix(".tmp")
    tmp.write_text(ADMIN_PASSWORD_HASH)
    tmp.replace(PASSWORD_HASH_FILE)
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
    club: str = ""


def _player_matches(player: str) -> list[PlayerMatch]:
    return sorted(
        (PlayerMatch(mat=m.mat, start_time=m.start_time, poule=m.poule, club=m.club)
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

class LoginRequest(BaseModel):
    name: str


class LoginResponse(BaseModel):
    player: str
    matches: list[PlayerMatch]


@app.get("/api/health")
def health():
    return {"status": "ok", "matches": len(matches)}


@app.post("/api/login", response_model=LoginResponse)
def login(req: LoginRequest):
    player = _find_player(req.name)
    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return LoginResponse(player=player, matches=_player_matches(player))


@app.post("/api/admin/seed")
def reseed(_: None = Depends(require_admin)):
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
async def upload_sheet(file: UploadFile = File(...), _: None = Depends(require_admin)):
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
