"""In-process API test using FastAPI TestClient (no network needed)."""
import io
import os
from datetime import datetime, timedelta, timezone

# Auth env must be set before importing main: temp SQLite DB (bootstrap admin
# gets ADMIN_PASSWORD), stable JWT secret for crafting tokens in the test.
import tempfile

TEST_DB = os.path.join(tempfile.gettempdir(), "judo_test.db")
for suffix in ("", "-wal", "-shm"):
    path = TEST_DB + suffix
    if os.path.exists(path):
        os.remove(path)
os.environ["JUDO_DB"] = TEST_DB
os.environ["ADMIN_PASSWORD"] = "testpw"  # bootstrap admin password
TEST_JWT_SECRET = "test-secret-0123456789abcdef0123456789abcdef"
os.environ["JWT_SECRET"] = TEST_JWT_SECRET

from fastapi.testclient import TestClient
from openpyxl import Workbook

from main import app
import main as main_module
from db import list_schedule

client = TestClient(app)


# health: minimal response — no internal counts leaked
r = client.get("/api/health")
assert r.status_code == 200 and r.json() == {"status": "ok"}, r.text
print("health:", r.json())

# player lookup on an empty schedule -> 404
r = client.post("/api/login", json={"name": "Anna de Vries"})
assert r.status_code == 404, r.text
print("empty schedule: player lookup -> 404 ok")

# login: unknown player -> 404 (player lookups no longer record failures)
r = client.post("/api/login", json={"name": "Nobody Here"})
assert r.status_code == 404, r.text
print("unknown player -> 404 ok")

# admin auth: admin endpoints require a token
r = client.post("/api/admin/login", json={"username": "admin", "password": "wrong"})
assert r.status_code == 401, r.text
print("admin wrong password -> 401 ok")

r = client.post("/api/admin/login", json={"username": "admin", "password": "testpw"})
assert r.status_code == 200, r.text
token = r.json()["token"]
AUTH = {"Authorization": f"Bearer {token}"}
print("admin login ok")

# staff username login is case-insensitive
r = client.post("/api/admin/login", json={"username": "ADMIN", "password": "testpw"})
assert r.status_code == 200, r.text
print("case-insensitive username login ok")

# tampered token -> 401
r = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token[:-2]}xx"})
assert r.status_code == 401, r.text
print("tampered token -> 401 ok")

# expired token -> 401
import jwt as pyjwt

expired = pyjwt.encode(
    {"sub": "admin", "exp": datetime.now(timezone.utc) - timedelta(hours=1)},
    TEST_JWT_SECRET, algorithm="HS256",
)
r = client.get("/api/admin/users", headers={"Authorization": f"Bearer {expired}"})
assert r.status_code == 401, r.text
print("expired token -> 401 ok")

# valid JWT but wrong role -> 403 on admin endpoints
manager_token = pyjwt.encode(
    {"sub": "mgr", "role": "manager", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
    TEST_JWT_SECRET, algorithm="HS256",
)
r = client.get("/api/admin/users", headers={"Authorization": f"Bearer {manager_token}"})
assert r.status_code == 403, r.text
print("manager role on admin endpoint -> 403 ok")

r = client.get("/api/admin/users")
assert r.status_code == 401, r.text
print("admin endpoint without token -> 401 ok")


def tournament_row(time, club, poule, first, last, mat):
    row = [None] * 8
    row[0], row[1], row[3], row[5], row[6], row[7] = time, club, poule, first, last, mat
    return row


# upload without token -> 401
r = client.post("/api/admin/upload", files={"file": ("sheet.xlsx", io.BytesIO(b"x"), "application/octet-stream")})
assert r.status_code == 401, r.text
print("upload without token -> 401 ok")

# xlsx upload with the tournament layout: A time, C poule, E first, F last, G mat
wb = Workbook()
ws = wb.active
ws.append(["Starttijd wedstrijd", "Naam vereniging", None, "Klasse - poule", None, "First name", "Lastname", "Mat"])
ws.append(tournament_row("10:30", "AV Helvetica", "A1-2", "Kees", "de Boer", 2))
ws.append(tournament_row("10:45", "Judo Vermeend", "B1-1", "Mies", "Til", 1))
buf = io.BytesIO()
wb.save(buf)
buf.seek(0)
r = client.post("/api/admin/upload", files={"file": ("sheet.xlsx", buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}, headers=AUTH)
assert r.status_code == 200 and r.json()["matches"] == 2, r.text
print("xlsx upload ok:", r.json())

r = client.post("/api/login", json={"name": "kees de boer"})
assert r.status_code == 200, r.text
data = r.json()
m = data["matches"][0]
assert set(m.keys()) == {"mat", "start_time", "poule"}, m  # own data only, no club
assert data["player"] == "Kees de Boer", data  # case-insensitive match, canonical spelling
assert m["mat"] == 2 and m["start_time"].endswith("T10:30:00") and m["poule"] == "A1-2", m
print("post-upload login ok:", data["player"], m)

# xls upload (old Excel format, via xlrd) incl. an Excel serial time (0.5 = 12:00)
import xlwt

book = xlwt.Workbook()
sh = book.add_sheet("Sheet1")
for c, h in enumerate(["Starttijd wedstrijd", "Naam vereniging", "", "Klasse - poule", "", "First name", "Lastname", "Mat"]):
    sh.write(0, c, h)
sh.write(1, 0, "11:00"); sh.write(1, 1, "Judo Vermeend"); sh.write(1, 3, "C2-1"); sh.write(1, 5, "Piet"); sh.write(1, 6, "Post"); sh.write(1, 7, 3)
sh.write(2, 0, 0.5); sh.write(2, 1, "AV Helvetica"); sh.write(2, 3, "A1-1"); sh.write(2, 5, "Mies"); sh.write(2, 6, "Til"); sh.write(2, 7, 1)
buf = io.BytesIO()
book.save(buf)
buf.seek(0)
r = client.post("/api/admin/upload", files={"file": ("sheet.xls", buf, "application/vnd.ms-excel")}, headers=AUTH)
assert r.status_code == 200 and r.json()["matches"] == 2, r.text
print("xls upload ok:", r.json())

r = client.post("/api/login", json={"name": "piet post"})
m = r.json()["matches"][0]
assert m["mat"] == 3 and m["poule"] == "C2-1" and m["start_time"].endswith("T11:00:00"), m
print("xls string-time login ok:", m)

r = client.post("/api/login", json={"name": "mies til"})
m = r.json()["matches"][0]
assert m["mat"] == 1 and m["start_time"].endswith("T12:00:00"), m  # 0.5 serial = 12:00
print("xls serial-time login ok:", m)

# Reinitializing the schema must not clear the persisted schedule.
main_module.init_db()
assert len(list_schedule()) == 2, list_schedule()
r = client.post("/api/login", json={"name": "Mies Til"})
assert r.status_code == 200, r.text
print("schedule persists across database reinitialization")

# bad upload -> 400
r = client.post("/api/admin/upload", files={"file": ("sheet.txt", b"hello", "text/plain")}, headers=AUTH)
assert r.status_code == 400, r.text
assert len(list_schedule()) == 2, list_schedule()  # failed replacement keeps the old schedule
r = client.post("/api/login", json={"name": "Piet Post"})
assert r.status_code == 200, r.text
print("bad file -> 400 ok; previous schedule retained")

# change password: requires auth, correct current password, min length
r = client.post("/api/admin/password", json={"current_password": "testpw", "new_password": "newsecret123"})
assert r.status_code == 401, r.text
r = client.post("/api/admin/password", headers=AUTH, json={"current_password": "wrong", "new_password": "newsecret123"})
assert r.status_code == 400, r.text
r = client.post("/api/admin/password", headers=AUTH, json={"current_password": "testpw", "new_password": "short"})
assert r.status_code == 422, r.text
r = client.post("/api/admin/password", headers=AUTH, json={"current_password": "testpw", "new_password": "newsecret123"})
assert r.status_code == 200, r.text
r = client.get("/api/admin/users", headers=AUTH)
assert r.status_code == 401, r.text  # self-change revokes the current session too
print("change password ok; existing token revoked")

# old password no longer works, new one does
r = client.post("/api/admin/login", json={"username": "admin", "password": "testpw"})
assert r.status_code == 401, r.text
r = client.post("/api/admin/login", json={"username": "admin", "password": "newsecret123"})
assert r.status_code == 200, r.text
token = r.json()["token"]
AUTH = {"Authorization": f"Bearer {token}"}
print("login with new password ok")

# user management: admin only, validation, duplicates, listing
r = client.get("/api/admin/users")
assert r.status_code == 401, r.text
r = client.post("/api/admin/users", headers=AUTH, json={
    "username": "mgr1", "role": "manager", "password": "managerpw123", "club": "AV Helvetica"})
assert r.status_code == 200, r.text
r = client.post("/api/admin/users", headers=AUTH, json={
    "username": "mgr1", "role": "manager", "password": "managerpw123"})
assert r.status_code == 409, r.text  # duplicate username
r = client.post("/api/admin/users", headers=AUTH, json={
    "username": "mgr2", "role": "manager", "password": "short"})
assert r.status_code == 422, r.text  # too short
r = client.post("/api/admin/users", headers=AUTH, json={
    "username": "mgr2", "role": "superuser", "password": "managerpw123"})
assert r.status_code == 422, r.text  # invalid role
r = client.get("/api/admin/users", headers=AUTH)
users = r.json()["users"]
assert any(u["username"] == "mgr1" and u["role"] == "manager" and u["club"] == "AV Helvetica" for u in users), users
assert all("password_hash" not in u for u in users), users  # no hashes leaked
print("user management ok")

# clubs endpoint: distinct clubs from the currently uploaded sheet
r = client.get("/api/admin/clubs")
assert r.status_code == 401, r.text
r = client.get("/api/admin/clubs", headers=AUTH)
assert r.status_code == 200, r.text
assert set(r.json()["clubs"]) == {"AV Helvetica", "Judo Vermeend"}, r.text  # xls upload data
print("clubs endpoint ok")

# the new manager can log in, but gets 403 on admin endpoints
r = client.post("/api/admin/login", json={"username": "mgr1", "password": "managerpw123"})
assert r.status_code == 200, r.text
mgr_auth = {"Authorization": f"Bearer {r.json()['token']}"}
r = client.get("/api/admin/users", headers=mgr_auth)
assert r.status_code == 403, r.text
print("manager login ok, admin endpoints -> 403")

# manager players endpoint: own club only
r = client.get("/api/manager/players")
assert r.status_code == 401, r.text
r = client.get("/api/manager/players", headers=AUTH)  # admin token, wrong role
assert r.status_code == 403, r.text
r = client.get("/api/manager/players", headers=mgr_auth)
assert r.status_code == 200, r.text
data = r.json()
assert data["club"] == "AV Helvetica", data
# current store is the xls upload: only Mies Til belongs to AV Helvetica
assert [p["name"] for p in data["players"]] == ["Mies Til"], data
assert set(data["players"][0].keys()) == {"name", "start_time", "mat", "poule"}, data
print("manager players ok:", data["club"], [p["name"] for p in data["players"]])

# manager self-service password change: own account only, current password required
r = client.post("/api/manager/password", json={"current_password": "managerpw123", "new_password": "managerpw456"})
assert r.status_code == 401, r.text
r = client.post("/api/manager/password", headers=AUTH, json={"current_password": "testpw", "new_password": "managerpw456"})
assert r.status_code == 403, r.text  # admin token cannot use the manager endpoint
r = client.post("/api/manager/password", headers=mgr_auth, json={"current_password": "wrong", "new_password": "managerpw456"})
assert r.status_code == 400, r.text
r = client.post("/api/manager/password", headers=mgr_auth, json={"current_password": "managerpw123", "new_password": "short"})
assert r.status_code == 422, r.text
r = client.post("/api/manager/password", headers=mgr_auth, json={"current_password": "managerpw123", "new_password": "managerpw456"})
assert r.status_code == 200, r.text
r = client.get("/api/manager/players", headers=mgr_auth)
assert r.status_code == 401, r.text  # self-change revokes the current session too
r = client.post("/api/manager/login", json={"username": "mgr1", "password": "managerpw123"})
assert r.status_code == 401, r.text  # old password no longer works
r = client.post("/api/manager/login", json={"username": "mgr1", "password": "managerpw456"})
assert r.status_code == 200, r.text
mgr_auth = {"Authorization": f"Bearer {r.json()['token']}"}
print("manager change password ok")

# admin password reset: validates input and revokes the target's sessions
r = client.post("/api/admin/users/reset-password", json={"username": "mgr1", "new_password": "newmanagerpw123"})
assert r.status_code == 401, r.text  # no token
r = client.post("/api/admin/users/reset-password", headers=AUTH, json={"username": "admin", "new_password": "whatever123"})
assert r.status_code == 400, r.text  # own account must use change-password
r = client.post("/api/admin/users/reset-password", headers=AUTH, json={"username": "ghost", "new_password": "whatever123"})
assert r.status_code == 404, r.text
r = client.post("/api/admin/users/reset-password", headers=AUTH, json={"username": "mgr1", "new_password": "short"})
assert r.status_code == 422, r.text
r = client.post("/api/admin/users/reset-password", headers=AUTH, json={"username": "mgr1", "new_password": "newmanagerpw123"})
assert r.status_code == 200, r.text
r = client.get("/api/manager/players", headers=mgr_auth)
assert r.status_code == 401, r.text  # existing session revoked by the reset
r = client.post("/api/admin/login", json={"username": "mgr1", "password": "managerpw456"})
assert r.status_code == 401, r.text  # old password no longer works
r = client.post("/api/admin/login", json={"username": "mgr1", "password": "newmanagerpw123"})
assert r.status_code == 200, r.text
mgr_auth = {"Authorization": f"Bearer {r.json()['token']}"}  # fresh token for the deletion test
print("admin password reset ok")

# account deletion: admin only, no self-delete, deleted users' tokens die
r = client.post("/api/admin/users/delete", json={"usernames": ["mgr1"]})
assert r.status_code == 401, r.text
r = client.post("/api/admin/users/delete", headers=AUTH, json={"usernames": ["admin"]})
assert r.status_code == 400, r.text  # self-delete blocked
r = client.post("/api/admin/users/delete", headers=AUTH, json={"usernames": ["mgr1"]})
assert r.status_code == 200 and r.json()["deleted"] == 1, r.text
r = client.get("/api/admin/users", headers=AUTH)
assert all(u["username"] != "mgr1" for u in r.json()["users"]), r.text
r = client.get("/api/manager/players", headers=mgr_auth)
assert r.status_code == 401, r.text  # deleted user's token no longer works
print("account deletion ok")

# player lookup: coarse flood guard only — 404s never escalate, no backoff.
# Reset the hit window first: earlier tests already made lookups from this IP.
main_module.player_login_hits.clear()
cap = main_module.PLAYER_LOGIN_MAX_PER_MIN
for i in range(cap):
    r = client.post("/api/login", json={"name": "Nobody XYZ"})
    assert r.status_code == 404, f"attempt {i + 1}: {r.text}"  # 404s never escalate
r = client.post("/api/login", json={"name": "Nobody XYZ"})
assert r.status_code == 429, r.text  # only the raw flood cap trips
# a valid name is equally capped, and works again immediately after a reset
main_module.player_login_hits.clear()
r = client.post("/api/login", json={"name": "Mies Til"})
assert r.status_code == 200, r.text
print("player lookup flood guard ok (404s never escalate)")

# staff login: both per-IP and per-username keys apply, either may trip
other = TestClient(app, client=("10.9.9.9", 50000))
for i in range(5):
    r = client.post("/api/admin/login", json={"username": "victim", "password": "wrongpass1"})
    assert r.status_code == 401, f"attempt {i + 1}: {r.text}"
# same username from a different IP is still blocked (username key tripped)
r = other.post("/api/admin/login", json={"username": "victim", "password": "wrongpass1"})
assert r.status_code == 429, r.text
# a different username from that other IP is fine (fresh buckets)
r = other.post("/api/admin/login", json={"username": "someone", "password": "wrongpass1"})
assert r.status_code == 401, r.text
# the default IP is blocked too now (its IP key tripped)
r = client.post("/api/admin/login", json={"username": "someone", "password": "wrongpass1"})
assert r.status_code == 429, r.text
main_module.login_failures.clear()  # reset for the staff rate-limit test below
print("staff dual-key rate limit ok")

# rate limiting: 5 failed logins allowed, the 6th within 5 min -> 429
for i in range(5):
    r = client.post("/api/admin/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401, f"attempt {i + 1}: {r.text}"
r = client.post("/api/admin/login", json={"username": "admin", "password": "wrong"})
assert r.status_code == 429, r.text
print("rate limit -> 429 ok")

# prometheus metrics endpoint
r = client.get("/metrics")
assert r.status_code == 200, r.text
body = r.text
assert "judo_http_requests_total" in body, body[:500]
assert "judo_http_request_duration_seconds" in body, body[:500]
assert 'path="/api/login"' in body, "login requests should be counted"
print("metrics ok: counters and latency histogram exposed")

print("ALL BACKEND TESTS PASSED")
