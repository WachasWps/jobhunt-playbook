import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from jobhunt.warm_intros import (
    companies_match,
    main,
    read_connections,
)

SAMPLE_CONNECTIONS = """Notes:
"When exporting your connections, LinkedIn includes a short preamble."

First Name,Last Name,Email Address,Company,Position,Connected On
Riya,Kapoor,riya.kapoor@acme.example,Acme Inc.,Staff Engineer,01 Jan 2025
Aarav,Mehta,aarav.mehta@other.example,Other Corp,Product Manager,02 Jan 2025
"""


class TestWarmIntros(unittest.TestCase):
    def test_read_connections_skips_preamble(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            conn_path = Path(tmp) / "Connections.csv"
            conn_path.write_text(SAMPLE_CONNECTIONS, encoding="utf-8")
            rows = read_connections(conn_path)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["First Name"], "Riya")
        self.assertEqual(rows[0]["Last Name"], "Kapoor")
        self.assertEqual(rows[0]["Company"], "Acme Inc.")

    def test_companies_match(self) -> None:
        self.assertTrue(companies_match("Acme Inc.", "ACME"))
        self.assertFalse(companies_match("Acme", "Acmeify"))

    def test_main_prints_match_and_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            conn_path = root / "Connections.csv"
            conn_path.write_text(SAMPLE_CONNECTIONS, encoding="utf-8")

            tracker_dir = root / "tracker"
            tracker_dir.mkdir(parents=True)
            (tracker_dir / "applications.csv").write_text(
                "company,role\nAcme,Backend Engineer\n",
                encoding="utf-8",
            )

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main(["--connections", str(conn_path), "--root", str(root)])

        self.assertEqual(code, 0)
        self.assertIn(
            "Acme | Riya Kapoor | Staff Engineer | Backend Engineer",
            stdout.getvalue(),
        )

    def test_main_missing_connections_returns_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "missing.csv"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = main(["--connections", str(missing), "--root", str(root)])

        self.assertEqual(code, 2)
        self.assertIn("not found", stderr.getvalue().lower())
    companies_match,
    main,
    read_connections,
)

SAMPLE_CONNECTIONS = """Notes:
"When exporting your connections, LinkedIn includes a short preamble."

First Name,Last Name,Email Address,Company,Position,Connected On
Riya,Kapoor,riya.kapoor@acme.example,Acme Inc.,Staff Engineer,01 Jan 2025
Aarav,Mehta,aarav.mehta@other.example,Other Corp,Product Manager,02 Jan 2025
"""


class TestWarmIntros(unittest.TestCase):
    def test_read_connections_skips_preamble(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            conn_path = Path(tmp) / "Connections.csv"
            conn_path.write_text(SAMPLE_CONNECTIONS, encoding="utf-8")
            rows = read_connections(conn_path)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["First Name"], "Riya")
        self.assertEqual(rows[0]["Last Name"], "Kapoor")
        self.assertEqual(rows[0]["Company"], "Acme Inc.")

    def test_companies_match(self) -> None:
        self.assertTrue(companies_match("Acme Inc.", "ACME"))
        self.assertFalse(companies_match("Acme", "Acmeify"))

    def test_main_prints_match_and_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            conn_path = root / "Connections.csv"
            conn_path.write_text(SAMPLE_CONNECTIONS, encoding="utf-8")

            tracker_dir = root / "tracker"
            tracker_dir.mkdir(parents=True)
            (tracker_dir / "applications.csv").write_text(
                "company,role\nAcme,Backend Engineer\n",
                encoding="utf-8",
            )

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main(["--connections", str(conn_path), "--root", str(root)])

        self.assertEqual(code, 0)
        self.assertIn(
            "Acme | Riya Kapoor | Staff Engineer | Backend Engineer",
            stdout.getvalue(),
        )

    def test_main_missing_connections_returns_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "missing.csv"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = main(["--connections", str(missing), "--root", str(root)])

        self.assertEqual(code, 2)
        self.assertIn("not found", stderr.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
