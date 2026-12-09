import os
import sqlite3
import tempfile
import tkinter as tk
from abc import ABC, abstractmethod
from datetime import datetime
from tkinter import messagebox, ttk

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

from database_manager import database_manager


CREDENTIALS_FILE = os.path.join(database_manager.base_dir, "credentials.json")
TOKEN_FILE = os.path.join(database_manager.base_dir, "token.json")
SCOPES = ["https://www.googleapis.com/auth/drive.file"]


class BackupRestoreAdapter(ABC):
    @abstractmethod
    def backup(self, show_message=True):
        """Create a backup using the configured storage provider."""

    @abstractmethod
    def restore(self):
        """Restore a backup using the configured storage provider."""


def drive_service():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE, SCOPES
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("drive", "v3", credentials=creds)


class GoogleDriveBackupAdapter(BackupRestoreAdapter):
    def backup(self, show_message=True):
        path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
                path = f.name

            target = sqlite3.connect(path)
            try:
                with database_manager.connect() as source:
                    source.backup(target)
            finally:
                target.close()

            service = drive_service()
            name = "healthpost_" + datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            ) + ".db"

            service.files().create(
                body={"name": name},
                media_body=MediaFileUpload(
                    path, mimetype="application/octet-stream"
                ),
                fields="id"
            ).execute()

            if show_message:
                messagebox.showinfo("Backup", "Backup uploaded to Google Drive!")

        except Exception as e:
            messagebox.showerror("Backup failed", str(e))

        finally:
            if path and os.path.exists(path):
                os.remove(path)

    def restore(self):
        try:
            service = drive_service()

            files = service.files().list(
                q="trashed = false",
                pageSize=100,
                orderBy="name desc",
                fields="files(id,name)"
            ).execute()["files"]

            backups = [f for f in files
                       if f["name"].startswith("healthpost_")
                       and f["name"].endswith(".db")]

            if not backups:
                messagebox.showinfo("Restore", "No backups found.")
                return

            win = tk.Toplevel()
            win.title("Choose a backup")
            box = tk.Listbox(win, width=40, height=10)
            box.pack(padx=10, pady=10)

            for b in backups:
                box.insert("end", b["name"])

            def download():
                selection = box.curselection()
                if not selection:
                    messagebox.showerror("Restore", "Select a backup.")
                    return

                backup = backups[selection[0]]
                if not messagebox.askyesno(
                    "Confirm restore",
                    "Replace current records with this backup?"
                ):
                    return

                win.destroy()
                temp = None

                try:
                    recovery_dir = os.path.join(
                        database_manager.base_dir, "recovery"
                    )
                    os.makedirs(recovery_dir, exist_ok=True)

                    request = service.files().get_media(
                        fileId=backup["id"]
                    )

                    with tempfile.NamedTemporaryFile(
                        suffix=".db",
                        dir=database_manager.base_dir,
                        delete=False,
                    ) as f:
                        temp = f.name

                    with open(temp, "wb") as f:
                        downloader = MediaIoBaseDownload(f, request)
                        done = False
                        while not done:
                            _, done = downloader.next_chunk()

                    test = sqlite3.connect(temp)
                    tables = {r[0] for r in test.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )}
                    test.close()

                    if not {"users", "patients", "medicines", "visits"} <= tables:
                        raise ValueError("This is not a valid HealthPost backup.")

                    safety = os.path.join(
                        recovery_dir,
                        "before_restore_" +
                        datetime.now().strftime("%Y%m%d_%H%M%S") + ".db"
                    )

                    target = sqlite3.connect(safety)
                    try:
                        with database_manager.connect() as source:
                            source.backup(target)
                    finally:
                        target.close()

                    os.replace(temp, database_manager.db_path)
                    temp = None

                    messagebox.showinfo(
                        "Restore complete",
                        "Backup restored. Restart HealthPost to see the records."
                    )

                except Exception as e:
                    messagebox.showerror("Restore failed", str(e))

                finally:
                    if temp and os.path.exists(temp):
                        os.remove(temp)

            ttk.Button(win, text="Restore selected",
                       command=download).pack(pady=5)

        except Exception as e:
            messagebox.showerror("Restore failed", str(e))


_default_adapter = GoogleDriveBackupAdapter()


def backup_to_drive(show_message=True):
    """Compatibility wrapper for existing callers."""
    _default_adapter.backup(show_message=show_message)


def restore_from_drive():
    """Compatibility wrapper for existing callers."""
    _default_adapter.restore()
