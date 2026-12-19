"""Create a user (admin or manager) in the SQLite user database.

Usage:
    .venv/bin/python create_user.py <username> <admin|manager> [password] [club]

The role is REQUIRED — there is no default, so a typo can never silently
create an admin account. Password is prompted (hidden) if not passed.
Examples:
    .venv/bin/python create_user.py bob admin
    .venv/bin/python create_user.py manager1 manager 'secret' 'AV Helvetica'
"""
import getpass
import sys

from db import create_user, init_db

if len(sys.argv) < 3:
    sys.exit(__doc__)

init_db()

username = sys.argv[1]
role = sys.argv[2]
password = sys.argv[3] if len(sys.argv) > 3 else getpass.getpass("Password: ")
club = sys.argv[4] if len(sys.argv) > 4 else ""

create_user(username, role, password, club)
print(f"Created {role} '{username}'" + (f" (club: {club})" if club else ""))
