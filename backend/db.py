"""SQLite store for admin/manager accounts and the tournament schedule.

Passwords are Argon2id hashes (salt embedded), never plaintext. The DB path
comes from JUDO_DB (default: judo.db next to this file). Rate limiting stays
in process memory (see main.py), so the service runs a single uvicorn worker;
only users and schedule entries live in this database.
"""
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from pwdlib import PasswordHash

DB_PATH = os.getenv("JUDO_DB", str(Path(__file__).parent / "judo.db"))
password_hasher = PasswordHash.recommended()  # Argon2id


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def transaction():
    """Run a short write transaction on a connection owned by this operation."""
    with closing(connect()) as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def _insert_user(
    conn: sqlite3.Connection,
    username: str,
    role: str,
    password_hash: str,
    club: str = "",
) -> None:
    conn.execute(
        "INSERT INTO users (username, role, password_hash, club) VALUES (?, ?, ?, ?)",
        (username, role, password_hash, club),
    )


def _init_schedule_table(conn: sqlite3.Connection) -> None:
    """Create the schedule table, migrating the legacy matches layout."""
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "matches" in tables and "schedule_entries" in tables:
        raise RuntimeError(
            "Cannot migrate schedule: both matches and schedule_entries exist"
        )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schedule_entries (
            id INTEGER PRIMARY KEY,
            mat INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            player_name TEXT NOT NULL,
            poule TEXT NOT NULL DEFAULT '',
            club TEXT NOT NULL DEFAULT ''
        )
        """
    )
    if "matches" in tables:
        # Legacy rows held one player in player1; player2 was unused.
        conn.execute(
            """
            INSERT INTO schedule_entries (id, mat, start_time, player_name, poule, club)
            SELECT id, mat, start_time, player1, poule, club FROM matches
            """
        )
        conn.execute("DROP TABLE matches")


def init_db() -> None:
    """Create/migrate the schema and bootstrap the first admin if configured.

    Bootstrapping only happens when ADMIN_PASSWORD is explicitly set on an
    empty user database; there is no default password or demo schedule.
    """
    with transaction() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('admin', 'manager')),
                password_hash TEXT NOT NULL,
                club TEXT NOT NULL DEFAULT '',
                session_version INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        # Migration for older DBs: session_version revokes tokens on password changes.
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "session_version" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0"
            )
        _init_schedule_table(conn)
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'").fetchone()
        if row["c"] == 0:
            password = os.getenv("ADMIN_PASSWORD")
            if password:
                _insert_user(
                    conn,
                    os.getenv("ADMIN_USERNAME", "admin"),
                    "admin",
                    password_hasher.hash(password),
                )
            else:
                print(
                    "WARNING: no admin user exists. Create one with: "
                    ".venv/bin/python create_user.py <username> admin"
                )


def create_user(username: str, role: str, password: str, club: str = "") -> None:
    if role not in ("admin", "manager"):
        raise ValueError(f"invalid role: {role}")
    with transaction() as conn:
        _insert_user(conn, username, role, password_hasher.hash(password), club)


def get_user(username: str) -> sqlite3.Row | None:
    # COLLATE NOCASE: staff login usernames are case-insensitive.
    with closing(connect()) as conn:
        return conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)
        ).fetchone()


def verify_user(username: str, password: str) -> sqlite3.Row | None:
    """Return the user row if the password matches, else None."""
    user = get_user(username)
    if user is None:
        return None
    if not password_hasher.verify(password, user["password_hash"]):
        return None
    return user


def update_password(username: str, new_password: str, revoke: bool = False) -> None:
    """Set a new password hash. With revoke=True, increment session_version so
    all existing JWTs for this user stop validating immediately."""
    password_hash = password_hasher.hash(new_password)
    with transaction() as conn:
        if revoke:
            conn.execute(
                "UPDATE users SET password_hash = ?, session_version = session_version + 1 "
                "WHERE username = ?",
                (password_hash, username),
            )
        else:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE username = ?",
                (password_hash, username),
            )


def list_users() -> list[dict]:
    """All users without their password hashes."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT username, role, club FROM users ORDER BY username"
        ).fetchall()
        return [dict(r) for r in rows]


def delete_users(usernames: list[str]) -> int:
    """Delete users by name (case-insensitive). Returns the number deleted."""
    if not usernames:
        return 0
    placeholders = ",".join("?" for _ in usernames)
    with transaction() as conn:
        cur = conn.execute(
            f"DELETE FROM users WHERE username COLLATE NOCASE IN ({placeholders})",
            usernames,
        )
        return cur.rowcount


def replace_schedule(entries: list[dict]) -> None:
    """Atomically replace the complete tournament schedule."""
    with transaction() as conn:
        conn.execute("DELETE FROM schedule_entries")
        conn.executemany(
            """
            INSERT INTO schedule_entries (id, mat, start_time, player_name, poule, club)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    entry["id"],
                    entry["mat"],
                    entry["start_time"].isoformat(),
                    entry["player_name"],
                    entry.get("poule", ""),
                    entry.get("club", ""),
                )
                for entry in entries
            ],
        )


def list_schedule() -> list[dict]:
    """Return all schedule entries with start_time restored to a datetime."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT id, mat, start_time, player_name, poule, club "
            "FROM schedule_entries ORDER BY id"
        ).fetchall()
    result = []
    for row in rows:
        entry = dict(row)
        entry["start_time"] = datetime.fromisoformat(entry["start_time"])
        result.append(entry)
    return result
