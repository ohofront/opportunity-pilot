import sqlite3
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from backend.engine.ledger import EventLedger


class DatabaseLifecycleTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.ledger = EventLedger(
            db_path=(
                Path(self.temp_dir.name)
                / "lifecycle-test.db"
            )
        )

    def tearDown(self):

        self.temp_dir.cleanup()

    def test_t69_connection_closed_after_context(self):

        with self.ledger.connect() as conn:

            result = conn.execute(
                "SELECT 1"
            ).fetchone()

            self.assertEqual(result[0], 1)

        with self.assertRaises(
            sqlite3.ProgrammingError
        ):

            conn.execute("SELECT 1")

    def test_t70_connection_closed_after_exception(self):

        with self.assertRaises(ValueError):

            with self.ledger.connect() as conn:

                raise ValueError("Simulated error")

        with self.assertRaises(
            sqlite3.ProgrammingError
        ):

            conn.execute("SELECT 1")

    def test_t71_transaction_commit_preserved(self):

        with self.ledger.connect() as conn:

            conn.execute(
                "CREATE TABLE lifecycle_test "
                "(value TEXT)"
            )

            conn.execute(
                "INSERT INTO lifecycle_test VALUES (?)",
                ("committed",),
            )

        with self.ledger.connect() as conn:

            result = conn.execute(
                "SELECT value FROM lifecycle_test"
            ).fetchone()

        self.assertEqual(
            result[0],
            "committed",
        )

    def test_t72_transaction_rollback_preserved(self):

        with self.ledger.connect() as conn:

            conn.execute(
                "CREATE TABLE rollback_test "
                "(value TEXT)"
            )

        with self.assertRaises(ValueError):

            with self.ledger.connect() as conn:

                conn.execute(
                    "INSERT INTO rollback_test VALUES (?)",
                    ("not committed",),
                )

                raise ValueError("Force rollback")

        with self.ledger.connect() as conn:

            result = conn.execute(
                "SELECT COUNT(*) FROM rollback_test"
            ).fetchone()

        self.assertEqual(result[0], 0)


if __name__ == "__main__":

    unittest.main()
