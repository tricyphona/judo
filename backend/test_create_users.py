import contextlib
import io
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import call, patch

import create_users


class CreateUsersTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.csv_path = Path(self.tempdir.name) / "users.csv"

    def write_csv(self, content):
        self.csv_path.write_text(content, encoding="utf-8")

    def test_dry_run_validates_without_network(self):
        self.write_csv("club,username,password\nClub A,manager1,manager-pass-1\n")
        output = io.StringIO()
        with (
            patch("create_users.urllib.request.urlopen") as urlopen,
            contextlib.redirect_stdout(output),
        ):
            result = create_users.main(
                ["--base-url", "https://judo.example.org", str(self.csv_path)]
            )

        self.assertEqual(result, 0)
        urlopen.assert_not_called()
        self.assertIn("no changes made", output.getvalue())

    def test_apply_logs_in_and_creates_managers(self):
        self.write_csv(
            "club,username,password\n"
            "Club A,manager1,manager-pass-1\n"
            "Club B,manager2,manager-pass-2\n"
        )
        output = io.StringIO()
        with (
            patch("builtins.input", return_value="admin"),
            patch("create_users.getpass.getpass", return_value="admin-secret"),
            patch("create_users.request_json") as request,
            contextlib.redirect_stdout(output),
        ):
            request.side_effect = [
                {"token": "test-token"},
                {"status": "ok"},
                {"status": "ok"},
            ]
            result = create_users.main(
                [
                    "--base-url",
                    "https://judo.example.org",
                    "--apply",
                    str(self.csv_path),
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            request.call_args_list,
            [
                call(
                    "https://judo.example.org",
                    "/api/admin/login",
                    {"username": "admin", "password": "admin-secret"},
                ),
                call(
                    "https://judo.example.org",
                    "/api/admin/users",
                    {
                        "username": "manager1",
                        "role": "manager",
                        "password": "manager-pass-1",
                        "club": "Club A",
                    },
                    token="test-token",
                ),
                call(
                    "https://judo.example.org",
                    "/api/admin/users",
                    {
                        "username": "manager2",
                        "role": "manager",
                        "password": "manager-pass-2",
                        "club": "Club B",
                    },
                    token="test-token",
                ),
            ],
        )
        self.assertNotIn("secret", output.getvalue())
        self.assertNotIn("manager-pass", output.getvalue())

    def test_rejects_duplicate_usernames(self):
        self.write_csv(
            "club,username,password\n"
            "Club A,Manager1,manager-pass-1\n"
            "Club B,manager1,manager-pass-2\n"
        )
        with self.assertRaisesRegex(ValueError, "duplicate username"):
            create_users.load_managers(self.csv_path)

    def test_rejects_short_passwords(self):
        self.write_csv("club,username,password\nClub A,manager1,short\n")
        with self.assertRaisesRegex(ValueError, "at least 8 characters"):
            create_users.load_managers(self.csv_path)

    def test_rejects_insecure_remote_url(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            create_users.validate_base_url("http://judo.example.org")

    def test_http_error_does_not_expose_response_body(self):
        error = urllib.error.HTTPError(
            "https://judo.example.org/api/admin/users",
            400,
            "Bad Request",
            {},
            io.BytesIO(b'{"detail":"sensitive-response"}'),
        )
        with patch("create_users.urllib.request.urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                create_users.request_json(
                    "https://judo.example.org",
                    "/api/admin/users",
                    {"username": "manager1"},
                )

        self.assertNotIn("sensitive-response", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
