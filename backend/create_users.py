"""Validate a CSV and bulk-create manager accounts through the Judo admin API."""

import argparse
import csv
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Manager:
    club: str
    username: str
    password: str = field(repr=False)


def load_managers(path: Path) -> list[Manager]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"club", "username", "password"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("CSV header must be: club,username,password")

        managers = []
        seen = set()
        for row_number, row in enumerate(reader, start=2):
            club = (row.get("club") or "").strip()
            username = (row.get("username") or "").strip()
            password = row.get("password") or ""
            if not club or not username or not password:
                raise ValueError(
                    f"Row {row_number}: club, username and password are required"
                )
            if len(password) < 8:
                raise ValueError(
                    f"Row {row_number}: password must be at least 8 characters"
                )
            key = username.casefold()
            if key in seen:
                raise ValueError(f"Row {row_number}: duplicate username '{username}'")
            seen.add(key)
            managers.append(Manager(club, username, password))

    if not managers:
        raise ValueError("CSV contains no accounts")
    return managers


def validate_base_url(value: str) -> str:
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Base URL must be a valid HTTP(S) URL")
    if (
        parsed.username
        or parsed.password
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Base URL must be an origin without credentials or a path")
    if parsed.scheme == "http" and parsed.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise ValueError("HTTPS is required unless the host is localhost")
    return f"{parsed.scheme}://{parsed.netloc}"


def request_json(
    base_url: str, path: str, payload: dict, token: str | None = None
) -> dict:
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "judo-bulk-user-creator/1.0",
    }
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.close()
        raise RuntimeError(f"{path} returned HTTP {status}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{path} could not be reached: {exc.reason}") from None

    try:
        result = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError(f"{path} returned invalid JSON") from None
    if not isinstance(result, dict):
        raise RuntimeError(f"{path} returned an unexpected response")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv_file", type=Path, help="CSV with headers club,username,password"
    )
    parser.add_argument(
        "--base-url",
        required=True,
        help="Site origin, for example https://judo.example.org",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Log in and create accounts; without this flag only validate the CSV",
    )
    args = parser.parse_args(argv)

    try:
        base_url = validate_base_url(args.base_url)
        managers = load_managers(args.csv_file)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not args.apply:
        print(
            f"Validated {len(managers)} accounts; no changes made. "
            "Use --apply to create them."
        )
        return 0

    admin_username = input("Admin username: ").strip()
    admin_password = getpass.getpass("Admin password: ")
    if not admin_username or not admin_password:
        print("Error: admin username and password are required", file=sys.stderr)
        return 1

    created = 0
    try:
        login = request_json(
            base_url,
            "/api/admin/login",
            {"username": admin_username, "password": admin_password},
        )
        token = login.get("token")
        if not isinstance(token, str) or not token:
            raise RuntimeError("Login response did not contain a token")

        for manager in managers:
            request_json(
                base_url,
                "/api/admin/users",
                {
                    "username": manager.username,
                    "role": "manager",
                    "password": manager.password,
                    "club": manager.club,
                },
                token=token,
            )
            created += 1
            print(f"Created manager '{manager.username}' for '{manager.club}'")
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        if created:
            print(
                f"{created} account(s) were created before the failure",
                file=sys.stderr,
            )
        return 1

    print(f"Created {created} manager accounts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
