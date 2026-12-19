"""Generate an ADMIN_PASSWORD_HASH for production use.

Usage:
    .venv/bin/python hash_password.py            # prompts for the password
    .venv/bin/python hash_password.py 'secret'   # or pass it as an argument

Put the printed hash in the ADMIN_PASSWORD_HASH environment variable when
starting the backend. The hash contains the algorithm, salt and cost factors,
so it is safe to store in env/config — the plaintext password is never stored.
"""
import getpass
import sys

from pwdlib import PasswordHash

password = sys.argv[1] if len(sys.argv) > 1 else getpass.getpass("Admin password: ")
print(PasswordHash.recommended().hash(password))
