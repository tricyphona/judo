"""Create a user (admin or manager) in the SQLite user database.

Usage:
    .venv/bin/python create_user.py <username> [admin|manager] [password] [club]

Prompts for anything not passed as an argument. Examples:
    .venv/bin/python create_user.py admin
    .venv/bin/python create_user.py manager1 manager 'secret' 'AV Helvetica'
"""
import getpass
import sys

from db import create_user, init_db

init_db()

username = sys.argv[1] if len(sys.argv) > 1 else input("Username: ")
role = sys.argv[2] if len(sys.argv) > 2 else "admin"
password = sys.argv[3] if len(sys.argv) > 3 else getpass.getpass("Password: ")
club = sys.argv[4] if len(sys.argv) > 4 else ""

create_user(username, role, password, club)
print(f"Created {role} '{username}'" + (f" (club: {club})" if club else ""))
