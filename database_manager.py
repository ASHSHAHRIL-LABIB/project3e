import os
import sqlite3
import threading
from contextlib import contextmanager

from password import hash_password


class DatabaseManager:
    _instance = None
    _instance_lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(self.base_dir, "healthpost.db")
        self.connection_timeout = 5
        self._initialized = True

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=self.connection_timeout)
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self):
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS users(
                username TEXT PRIMARY KEY, password TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS patients(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, age INTEGER, phone TEXT unique);
            CREATE TABLE IF NOT EXISTS medicines(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, stock INTEGER NOT NULL DEFAULT 0,
                threshold INTEGER NOT NULL DEFAULT 10,
                price integer not null default 0,
                expiry_date TEXT, generic_name TEXT);
            CREATE TABLE IF NOT EXISTS visits(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER, medicine_id INTEGER,
                quantity INTEGER, date TEXT DEFAULT CURRENT_DATE);
            """)
            if not db.execute("SELECT 1 FROM users").fetchone():
                db.execute(
                    "INSERT INTO users VALUES (?, ?)",
                    ("admin", hash_password("admin")),
                )


database_manager = DatabaseManager()
