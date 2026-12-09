import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from database_manager import database_manager
from medicine_management import MedicineManagement


class Entry:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def delete(self, *_args):
        self.value = ""


class MedicineTree:
    def __init__(self):
        self.rows = []

    def delete(self, *_args):
        self.rows = []

    def get_children(self):
        return ()

    def insert(self, *_args, **kwargs):
        self.rows.append(kwargs["values"])


class MedicineManagementTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = database_manager.db_path
        self.temp_dir = tempfile.TemporaryDirectory()
        database_manager.db_path = os.path.join(
            self.temp_dir.name, "test_healthpost.db"
        )
        database_manager.initialize()

        self.subject = MedicineManagement()
        self.subject.m_name = Entry("Aspirin")
        self.subject.m_stock = Entry("12")
        self.subject.m_threshold = Entry("5")
        self.subject.m_price = Entry("4.5")
        self.subject.m_expiry = Entry("2030-12-31")
        self.subject.m_generic = Entry("Acetylsalicylic acid")
        self.subject.m_tree = MedicineTree()
        self.subject.refresh_dispense = Mock()

    def tearDown(self):
        database_manager.db_path = self.original_db_path
        self.temp_dir.cleanup()

    def test_add_medicine_inserts_record_and_clears_name(self):
        self.subject.add_medicine()

        with database_manager.connect() as db:
            medicine = db.execute(
                "SELECT name,stock,threshold,price,expiry_date,generic_name "
                "FROM medicines"
            ).fetchone()

        self.assertEqual(
            medicine,
            ("Aspirin", 12, 5, 4.5, "2030-12-31",
             "Acetylsalicylic acid"),
        )
        self.assertEqual(self.subject.m_name.value, "")
        self.subject.refresh_dispense.assert_called_once()

    @patch("medicine_management.messagebox")
    def test_add_medicine_rejects_negative_stock(self, messagebox):
        self.subject.m_stock.value = "-1"

        self.subject.add_medicine()

        messagebox.showerror.assert_called_once_with(
            "Invalid data",
            "Enter a name and non-negative whole numbers.",
        )
        with database_manager.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        self.assertEqual(count, 0)

    @patch("medicine_management.messagebox")
    def test_add_medicine_rejects_missing_name(self, messagebox):
        self.subject.m_name.value = " "

        self.subject.add_medicine()

        messagebox.showerror.assert_called_once()
        with database_manager.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        self.assertEqual(count, 0)

    def test_refresh_medicines_marks_low_stock(self):
        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO medicines"
                "(name,stock,threshold,price,expiry_date,generic_name) "
                "VALUES(?,?,?,?,?,?)",
                ("Aspirin", 4, 5, 4.5, "2030-12-31", "ASA"),
            )

        self.subject.refresh_medicines()

        self.assertEqual(self.subject.m_tree.rows[0][1], "Aspirin LOW STOCK")

    def test_refresh_medicines_does_not_mark_stock_above_limit(self):
        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO medicines"
                "(name,stock,threshold,price,expiry_date,generic_name) "
                "VALUES(?,?,?,?,?,?)",
                ("Aspirin", 6, 5, 4.5, "2030-12-31", "ASA"),
            )

        self.subject.refresh_medicines()

        self.assertEqual(self.subject.m_tree.rows[0][1], "Aspirin")


if __name__ == "__main__":
    unittest.main()
