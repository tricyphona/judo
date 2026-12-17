"""In-process API test using FastAPI TestClient (no network needed)."""
import io
from datetime import datetime

from fastapi.testclient import TestClient
from openpyxl import Workbook

from main import app

client = TestClient(app)

# health + seed data: 20 matches, 8 players, 5 matches each, times relative to now
r = client.get("/api/health")
assert r.status_code == 200 and r.json()["matches"] == 20, r.text
print("health:", r.json())

r = client.post("/api/login", json={"name": "anna de vries"})
assert r.status_code == 200, r.text
seed_login = r.json()
assert len(seed_login["matches"]) == 5, seed_login

def to_min(t):
    dt = datetime.fromisoformat(t)
    return dt.hour * 60 + dt.minute

now_min = datetime.now().hour * 60 + datetime.now().minute
times = [to_min(m["start_time"]) for m in seed_login["matches"]]
assert min(times) < now_min < max(times), "seed should span past and future times"
print("seed login ok: 5 matches, spans past/future")

# login: case-insensitive name match, 5 matches sorted by time
r = client.post("/api/login", json={"name": "anna de vries"})
assert r.status_code == 200, r.text
data = r.json()
assert data["player"] == "Anna de Vries", data
assert len(data["matches"]) == 5, data
# privacy: login response bevat alleen mat + start_time, geen namen van anderen
assert all(set(m.keys()) == {"mat", "start_time"} for m in data["matches"]), data
starts = [m["start_time"] for m in data["matches"]]
assert starts == sorted(starts), starts
print("login ok:", data["player"], [(m["mat"], m["start_time"]) for m in data["matches"]])

# login: unknown player -> 404
r = client.post("/api/login", json={"name": "Nobody Here"})
assert r.status_code == 404, r.text
print("unknown player -> 404 ok")

# excel upload replaces the store
wb = Workbook()
ws = wb.active
ws.append(["Player 1", "Player 2", "Mat", "Start time"])
ws.append(["Kees de Boer", "Piet Post", 2, "10:30"])
ws.append(["Mies Til", "Anna de Vries", 1, "10:45"])
buf = io.BytesIO()
wb.save(buf)
buf.seek(0)
r = client.post("/api/admin/upload", files={"file": ("sheet.xlsx", buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
assert r.status_code == 200 and r.json()["matches"] == 2, r.text
print("upload ok:", r.json())

r = client.post("/api/login", json={"name": "kees de boer"})
assert r.status_code == 200, r.text
data = r.json()
assert data["matches"][0]["mat"] == 2 and data["matches"][0]["start_time"].endswith("T10:30:00"), data
print("post-upload login ok:", data["player"], data["matches"])

# bad upload -> 400
r = client.post("/api/admin/upload", files={"file": ("sheet.txt", b"hello", "text/plain")})
assert r.status_code == 400, r.text
print("bad file -> 400 ok")

# restore demo data
r = client.post("/api/admin/seed")
assert r.json()["matches"] == 20, r.text
print("reseed ok")

# prometheus metrics endpoint
r = client.get("/metrics")
assert r.status_code == 200, r.text
body = r.text
assert "judo_http_requests_total" in body, body[:500]
assert "judo_http_request_duration_seconds" in body, body[:500]
assert 'path="/api/login"' in body, "login requests should be counted"
print("metrics ok: counters and latency histogram exposed")

print("ALL BACKEND TESTS PASSED")
