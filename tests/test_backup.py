import os
import gc
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from database_manager import database_manager
from google_support import GoogleDriveBackupAdapter
from healthpost_main import HealthPost


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = database_manager.db_path
        self.temp_dir = tempfile.TemporaryDirectory()
        database_manager.db_path = os.path.join(
            self.temp_dir.name, "test_healthpost.db"
        )
        database_manager.initialize()

    def tearDown(self):
        database_manager.db_path = self.original_db_path
        gc.collect()
        self.temp_dir.cleanup()

    @patch("healthpost_main.messagebox")
    @patch("healthpost_main.filedialog")
    def test_local_backup_copies_database(self, filedialog, messagebox):
        backup_path = os.path.join(self.temp_dir.name, "backup.db")
        filedialog.asksaveasfilename.return_value = backup_path

        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO patients(name,age,phone) VALUES(?,?,?)",
                ("Alice", 30, "123"),
            )

        subject = HealthPost.__new__(HealthPost)
        subject.backup()

        self.assertTrue(os.path.exists(backup_path))
        backup = sqlite3.connect(backup_path)
        try:
            patient = backup.execute(
                "SELECT name,age,phone FROM patients"
            ).fetchone()
        finally:
            backup.close()

        self.assertEqual(patient, ("Alice", 30, "123"))
        messagebox.showinfo.assert_called_once_with("Backup", "Backup saved.")

    @patch("healthpost_main.messagebox")
    @patch("healthpost_main.filedialog")
    def test_local_restore_replaces_database(self, filedialog, messagebox):
        replacement_path = os.path.join(self.temp_dir.name, "replacement.db")
        replacement = sqlite3.connect(replacement_path)
        try:
            replacement.executescript(
                "CREATE TABLE users(username TEXT PRIMARY KEY, password TEXT);"
                "CREATE TABLE patients(id INTEGER PRIMARY KEY, name TEXT, "
                "age INTEGER, phone TEXT);"
                "CREATE TABLE medicines(id INTEGER PRIMARY KEY, name TEXT);"
                "CREATE TABLE visits(id INTEGER PRIMARY KEY);"
            )
            replacement.execute(
                "INSERT INTO patients(name,age,phone) VALUES(?,?,?)",
                ("Bob", 40, "456"),
            )
            replacement.commit()
        finally:
            replacement.close()

        filedialog.askopenfilename.return_value = replacement_path
        messagebox.askyesno.return_value = True

        subject = HealthPost.__new__(HealthPost)
        subject.restore()

        with database_manager.connect() as db:
            patient = db.execute(
                "SELECT name,age,phone FROM patients"
            ).fetchone()

        self.assertEqual(patient, ("Bob", 40, "456"))
        messagebox.showinfo.assert_called_once()

    @patch("google_support.messagebox")
    @patch("google_support.MediaFileUpload")
    @patch("google_support.drive_service")
    def test_google_drive_backup_calls_upload_service(
        self, drive_service, media_upload, messagebox
    ):
        uploaded = {}

        def execute():
            uploaded["executed"] = True
            return {"id": "backup-id"}

        create_request = Mock()
        create_request.execute.side_effect = execute
        service = Mock()
        service.files.return_value.create.return_value = create_request
        drive_service.return_value = service

        adapter = GoogleDriveBackupAdapter()
        adapter.backup(show_message=True)

        self.assertTrue(uploaded["executed"])
        service.files.return_value.create.assert_called_once()
        messagebox.showinfo.assert_called_once_with(
            "Backup", "Backup uploaded to Google Drive!"
        )

    @patch("google_support.messagebox")
    @patch("google_support.drive_service")
    def test_google_drive_backup_handles_missing_credentials(
        self, drive_service, messagebox
    ):
        drive_service.side_effect = RuntimeError("credentials unavailable")

        adapter = GoogleDriveBackupAdapter()
        adapter.backup(show_message=False)

        messagebox.showerror.assert_called_once_with(
            "Backup failed", "credentials unavailable"
        )


if __name__ == "__main__":
    unittest.main()
