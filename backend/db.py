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

    Bootstrap credentials come from ADMIN_USERNAME / ADMIN_PASSWORD
    (dev defaults: admin / judo-admin) and are only used on an empty DB.
    """
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('admin', 'manager')),
                password_hash TEXT NOT NULL,
                club TEXT NOT NULL DEFAULT ''
            )
            """
        )
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'").fetchone()
        if row["c"] == 0:
            create_user(
                os.getenv("ADMIN_USERNAME", "admin"),
                "admin",
                os.getenv("ADMIN_PASSWORD", "judo-admin"),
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
    with connect() as conn:
        return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def verify_user(username: str, password: str) -> sqlite3.Row | None:
    """Return the user row if the password matches, else None."""
    user = get_user(username)
    if user is None:
        return None
    if not password_hasher.verify(password, user["password_hash"]):
        return None
    return user


def update_password(username: str, new_password: str) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE username = ?",
            (password_hasher.hash(new_password), username),
        )
