import os
import tempfile
import unittest

from database_manager import database_manager
from password import verify_password


class DatabaseManagerTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = database_manager.db_path
        self.temp_dir = tempfile.TemporaryDirectory()
        database_manager.db_path = os.path.join(
            self.temp_dir.name, "test_healthpost.db"
        )

    def tearDown(self):
        database_manager.db_path = self.original_db_path
        self.temp_dir.cleanup()

    def test_initialize_creates_schema_and_default_admin(self):
        database_manager.initialize()

        with database_manager.connect() as db:
            tables = {
                row[0]
                for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            admin = db.execute(
                "SELECT password FROM users WHERE username='admin'"
            ).fetchone()

        self.assertTrue(
            {"users", "patients", "medicines", "visits"} <= tables
        )
        self.assertIsNotNone(admin)
        self.assertTrue(verify_password("admin", admin[0]))

    def test_initialize_is_idempotent(self):
        database_manager.initialize()
        database_manager.initialize()

        with database_manager.connect() as db:
            user_count = db.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]
            admin_count = db.execute(
                "SELECT COUNT(*) FROM users WHERE username='admin'"
            ).fetchone()[0]

        self.assertEqual(user_count, 1)
        self.assertEqual(admin_count, 1)

    def test_connect_rolls_back_failed_transaction(self):
        database_manager.initialize()

        with self.assertRaises(ValueError):
            with database_manager.connect() as db:
                db.execute(
                    "INSERT INTO users(username, password) VALUES (?, ?)",
                    ("test-user", "hash"),
                )
                raise ValueError("force rollback")

        with database_manager.connect() as db:
            row = db.execute(
                "SELECT 1 FROM users WHERE username='test-user'"
            ).fetchone()

        self.assertIsNone(row)


if __name__ == "__main__":
    unittest.main()
