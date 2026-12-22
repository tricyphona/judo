"""Isolated tests for schema initialization and schedule persistence.

Rate limiting is intentionally not covered here: those counters live in
process memory (main.py) and are exercised through test_api.py.
"""
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime

TEMP_DIR = tempfile.TemporaryDirectory()
TEST_DB = os.path.join(TEMP_DIR.name, "fresh.db")
LEGACY_DB = os.path.join(TEMP_DIR.name, "legacy.db")
os.environ["JUDO_DB"] = TEST_DB
os.environ["ADMIN_PASSWORD"] = "testpw"

import db  # noqa: E402


def entry(entry_id=1, name="Kees de Boer"):
    return {
        "id": entry_id,
        "mat": 2,
        "start_time": datetime(2026, 12, 20, 10, 30),
        "player_name": name,
        "poule": "A1-2",
        "club": "AV Helvetica",
    }


# Initialization is idempotent and bootstraps only one admin.
db.init_db()
db.init_db()
assert sum(user["role"] == "admin" for user in db.list_users()) == 1

# A fresh database starts with an empty schedule (no demo seed).
assert db.list_schedule() == []

# Schedule rows survive repeated initialization; a failed replacement rolls
# back so the previously uploaded schedule stays intact.
db.replace_schedule([entry()])
db.init_db()
assert db.list_schedule() == [entry()]
try:
    db.replace_schedule([entry(2, "New Player"), entry(2, "Duplicate ID")])
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("duplicate IDs should fail the replacement")
assert db.list_schedule() == [entry()]
print("schedule persistence and atomic replacement ok")

# Startup migrates the legacy one-player-per-row matches table without losing
# schedule data. The old indexes exercise databases created by earlier versions.
legacy_entries = [entry(), entry(2, "Mies Til")]
db.DB_PATH = LEGACY_DB
with closing(sqlite3.connect(LEGACY_DB)) as conn:
    conn.execute(
        """
        CREATE TABLE matches (
            id INTEGER PRIMARY KEY,
            mat INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            player1 TEXT NOT NULL,
            player2 TEXT NOT NULL DEFAULT '',
            poule TEXT NOT NULL DEFAULT '',
            club TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.executemany(
        """
        INSERT INTO matches (id, mat, start_time, player1, player2, poule, club)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                item["id"],
                item["mat"],
                item["start_time"].isoformat(),
                item["player_name"],
                "",
                item["poule"],
                item["club"],
            )
            for item in legacy_entries
        ],
    )
    conn.execute("CREATE INDEX idx_matches_player1 ON matches(player1)")
    conn.execute("CREATE INDEX idx_matches_player2 ON matches(player2)")
    conn.execute("CREATE INDEX idx_matches_club ON matches(club)")
    conn.commit()

db.init_db()
assert db.list_schedule() == legacy_entries
db.init_db()  # migration is idempotent after the old table is gone
assert db.list_schedule() == legacy_entries

with closing(sqlite3.connect(LEGACY_DB)) as conn:
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(schedule_entries)").fetchall()
    }
    indexes = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index'"
        ).fetchall()
    }
assert "matches" not in tables
assert "schedule_entries" in tables
assert columns == {"id", "mat", "start_time", "player_name", "poule", "club"}
assert not {"idx_matches_player1", "idx_matches_player2", "idx_matches_club"} & indexes
print("legacy schedule migration ok")

TEMP_DIR.cleanup()
print("ALL DATABASE TESTS PASSED")
