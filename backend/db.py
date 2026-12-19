"""SQLite user store for admin/manager accounts.

Schema: users(id, username, role, password_hash, club).
Passwords are Argon2id hashes (salt embedded), never plaintext.
The DB path comes from JUDO_DB (default: judo.db next to this file).
"""
import os
import sqlite3
from pathlib import Path

from pwdlib import PasswordHash

DB_PATH = os.getenv("JUDO_DB", str(Path(__file__).parent / "judo.db"))
password_hasher = PasswordHash.recommended()  # Argon2id


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the schema and bootstrap the first admin if none exists.

    Bootstrapping only happens when ADMIN_PASSWORD is explicitly set in the
    environment — there is no default password, so a fresh deployment never
    silently gets a known-credential admin account. Without it, a warning is
    printed and the operator creates the first user via create_user.py.
    """
    with connect() as conn:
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
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'").fetchone()
        if row["c"] == 0:
            password = os.getenv("ADMIN_PASSWORD")
            if password:
                create_user(os.getenv("ADMIN_USERNAME", "admin"), "admin", password)
            else:
                print(
                    "WARNING: no admin user exists. Create one with: "
                    ".venv/bin/python create_user.py <username> admin"
                )
        # Migration for older DBs: session_version revokes tokens on reset.
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "session_version" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0"
            )


def create_user(username: str, role: str, password: str, club: str = "") -> None:
    if role not in ("admin", "manager"):
        raise ValueError(f"invalid role: {role}")
    with connect() as conn:
        conn.execute(
            "INSERT INTO users (username, role, password_hash, club) VALUES (?, ?, ?, ?)",
            (username, role, password_hasher.hash(password), club),
        )


def get_user(username: str) -> sqlite3.Row | None:
    # COLLATE NOCASE: staff login usernames are case-insensitive.
    with connect() as conn:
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
    with connect() as conn:
        if revoke:
            conn.execute(
                "UPDATE users SET password_hash = ?, session_version = session_version + 1 "
                "WHERE username = ?",
                (password_hasher.hash(new_password), username),
            )
        else:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE username = ?",
                (password_hasher.hash(new_password), username),
            )


def list_users() -> list[dict]:
    """All users without their password hashes."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT username, role, club FROM users ORDER BY username"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_users(usernames: list[str]) -> int:
    """Delete users by name (case-insensitive). Returns the number deleted."""
    if not usernames:
        return 0
    placeholders = ",".join("?" for _ in usernames)
    with connect() as conn:
        cur = conn.execute(
            f"DELETE FROM users WHERE username COLLATE NOCASE IN ({placeholders})",
            usernames,
        )
        return cur.rowcount
