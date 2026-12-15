"""Judo tournament mat assignment API.

Players enter their name and see which mat they are expected at and when.
An admin uploads an Excel sheet with the match schedule.
"""

from __future__ import annotations

import io
import re
from datetime import datetime, time, timedelta
from time import perf_counter
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware
from openpyxl import load_workbook
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

app = FastAPI(title="Judo Tournament Mats")

# ------------------------------------------------------------- prometheus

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
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev: Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- data store

class Match(BaseModel):
    id: int
    mat: int
    start_time: str  # "HH:MM"
    player1: str
    player2: str


# In-memory store; replaced wholesale on each admin upload.
matches: list[Match] = []


def _seed() -> None:
    """Demo data so the app works before the admin uploads a sheet.

    8 players, 5 matches each (20 total). Times are relative to now so a
    tester immediately sees a passed (greyed), next (bold) and upcoming match.
    """
    global matches
    players = [
        "Anna de Vries", "Sanne Jansen", "Peter Bakker", "Lars Mulder",
        "Emma Visser", "Daan Smit", "Fleur Hendriks", "Jip de Groot",
    ]
    # 20 pairings; each player appears exactly 5 times.
    pairings = (
        [(players[i], players[(i + 3) % 8]) for i in range(8)]
        + [(players[i], players[(i + 5) % 8]) for i in range(8)]
        + [(players[0], players[1]), (players[2], players[3]),
           (players[4], players[5]), (players[6], players[7])]
    )
    # Minutes from now: some in the past, some roughly now, rest in the future.
    offsets = [-15, 0, 15, 30, 45, -15, 0, 2, 5, 7, 10,
               12, 14, 15, 17, 19, 20, 22, 25, 45]
    now = datetime.now()
    end_of_day = now.replace(hour=23, minute=59, second=0, microsecond=0)

    def at(offset: int) -> str:
        # Clamp to 23:59 so times never wrap past midnight and stay sortable.
        t = min(now + timedelta(minutes=offset), end_of_day)
        return t.strftime("%H:%M")

    matches = [
        Match(
            id=i + 1,
            mat=(i % 3) + 1,
            start_time=at(off),
            player1=p1,
            player2=p2,
        )
        for i, ((p1, p2), off) in enumerate(zip(pairings, offsets))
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


def _player_matches(player: str) -> list[Match]:
    return sorted(
        (m for m in matches if player in (m.player1, m.player2)),
        key=lambda m: m.start_time,
    )


def _parse_time(value) -> str:
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, datetime):
        return value.strftime("%H:%M")
    text = str(value).strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).strftime("%H:%M")
        except ValueError:
            continue
    raise ValueError(f"cannot parse time: {value!r}")


def _parse_mat(value) -> int:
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
    matches: list[Match]


@app.get("/api/health")
def health():
    return {"status": "ok", "matches": len(matches)}


@app.get("/api/matches", response_model=list[Match])
def get_matches():
    """Public: every match on every mat (names are visible to everyone)."""
    return sorted(matches, key=lambda m: (m.mat, m.start_time))


@app.get("/api/players", response_model=list[str])
def get_players():
    names = {p for m in matches for p in (m.player1, m.player2)}
    return sorted(names)


@app.post("/api/login", response_model=LoginResponse)
def login(req: LoginRequest):
    player = _find_player(req.name)
    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return LoginResponse(player=player, matches=_player_matches(player))


@app.post("/api/admin/seed")
def reseed():
    _seed()
    return {"status": "ok", "matches": len(matches)}


@app.post("/api/admin/upload")
async def upload_sheet(file: UploadFile = File(...)):
    """Admin uploads an .xlsx with columns: player1, player2, mat, time.

    Header names are matched case-insensitively and tolerate small variations
    (e.g. 'Player 1', 'Mat', 'Start time', 'Tijd').
    """
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Upload an .xlsx file")

    content = await file.read()
    try:
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read Excel file")

    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise HTTPException(status_code=400, detail="Excel file is empty")

    headers = [str(c).strip().lower() if c is not None else "" for c in rows[0]]

    def col(*keywords: str) -> Optional[int]:
        for i, h in enumerate(headers):
            if any(k in h for k in keywords):
                return i
        return None

    c_p1 = col("player 1", "player1", "speler 1", "name 1", "naam 1")
    c_p2 = col("player 2", "player2", "speler 2", "name 2", "naam 2", "opponent")
    c_mat = col("mat")
    c_time = col("time", "tijd", "start")
    if c_p1 is None or c_mat is None or c_time is None:
        raise HTTPException(
            status_code=400,
            detail="Need columns for player 1, mat and time (player 2 optional)",
        )

    global matches
    new_matches: list[Match] = []
    for row in rows[1:]:
        if row is None or all(c is None or str(c).strip() == "" for c in row):
            continue
        try:
            p1 = str(row[c_p1]).strip()
            p2 = str(row[c_p2]).strip() if c_p2 is not None and row[c_p2] else "TBD"
            mat = _parse_mat(row[c_mat])
            start = _parse_time(row[c_time])
        except (ValueError, IndexError) as exc:
            raise HTTPException(status_code=422, detail=f"Bad row {row!r}: {exc}")
        if not p1:
            continue
        new_matches.append(Match(
            id=len(new_matches) + 1, mat=mat, start_time=start,
            player1=p1, player2=p2,
        ))

    if not new_matches:
        raise HTTPException(status_code=400, detail="No match rows found in sheet")

    matches = new_matches
    return {"status": "ok", "matches": len(matches)}
