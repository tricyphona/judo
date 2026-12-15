"""In-process API test using FastAPI TestClient (no network needed)."""
import io

from fastapi.testclient import TestClient
from openpyxl import Workbook

from main import app

client = TestClient(app)

# health + seed data
r = client.get("/api/health")
assert r.status_code == 200 and r.json()["matches"] == 6, r.text
print("health:", r.json())

r = client.get("/api/players")
assert r.status_code == 200 and "Anna de Vries" in r.json(), r.text
print("players:", r.json())

r = client.get("/api/matches")
assert r.status_code == 200 and len(r.json()) == 6, r.text
print("matches:", len(r.json()))

# login: case-insensitive name match
r = client.post("/api/login", json={"name": "anna de vries"})
assert r.status_code == 200, r.text
data = r.json()
assert data["player"] == "Anna de Vries", data
assert [m["mat"] for m in data["matches"]] == [1, 1], data
assert data["matches"][0]["start_time"] == "09:00", data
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
assert data["matches"][0]["mat"] == 2 and data["matches"][0]["start_time"] == "10:30", data
print("post-upload login ok:", data["player"], data["matches"])

# bad upload -> 400
r = client.post("/api/admin/upload", files={"file": ("sheet.txt", b"hello", "text/plain")})
assert r.status_code == 400, r.text
print("bad file -> 400 ok")

# restore demo data
r = client.post("/api/admin/seed")
assert r.json()["matches"] == 6, r.text
print("reseed ok")

print("ALL BACKEND TESTS PASSED")
