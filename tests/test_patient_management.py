import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from database_manager import database_manager
from patient_management import PatientManagement


class Entry:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def delete(self, *_args):
        self.value = ""


class PatientTree:
    def __init__(self):
        self.rows = []

    def delete(self, *_args):
        self.rows = []

    def get_children(self):
        return ()

    def insert(self, *_args, **kwargs):
        self.rows.append(kwargs["values"])


class PatientManagementTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = database_manager.db_path
        self.temp_dir = tempfile.TemporaryDirectory()
        database_manager.db_path = os.path.join(
            self.temp_dir.name, "test_healthpost.db"
        )
        database_manager.initialize()

        self.subject = PatientManagement()
        self.subject.p_name = Entry("Alice")
        self.subject.p_age = Entry("30")
        self.subject.p_phone = Entry("123456")
        self.subject.p_tree = PatientTree()
        self.subject.refresh_dispense = Mock()

    def tearDown(self):
        database_manager.db_path = self.original_db_path
        self.temp_dir.cleanup()

    def test_add_patient_inserts_record_and_clears_form(self):
        self.subject.add_patient()

        with database_manager.connect() as db:
            patient = db.execute(
                "SELECT name,age,phone FROM patients"
            ).fetchone()

        self.assertEqual(patient, ("Alice", 30, "123456"))
        self.assertEqual(self.subject.p_name.value, "")
        self.assertEqual(self.subject.p_age.value, "")
        self.assertEqual(self.subject.p_phone.value, "")
        self.subject.refresh_dispense.assert_called_once()

    @patch("patient_management.messagebox")
    def test_add_patient_rejects_missing_name(self, messagebox):
        self.subject.p_name.value = " "

        self.subject.add_patient()

        messagebox.showerror.assert_called_once_with(
            "Missing name", "Enter the patient's name."
        )
        with database_manager.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        self.assertEqual(count, 0)

    @patch("patient_management.messagebox")
    def test_add_patient_rejects_invalid_age(self, messagebox):
        self.subject.p_age.value = "not-a-number"

        self.subject.add_patient()

        messagebox.showerror.assert_called_once_with(
            "Invalid age", "Age must be a number."
        )
        with database_manager.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        self.assertEqual(count, 0)

    def test_refresh_patients_loads_records_in_descending_id_order(self):
        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO patients(name,age,phone) VALUES(?,?,?)",
                ("First", 20, "111"),
            )
            db.execute(
                "INSERT INTO patients(name,age,phone) VALUES(?,?,?)",
                ("Second", 40, "222"),
            )

        self.subject.refresh_patients()

        self.assertEqual(
            [row[1] for row in self.subject.p_tree.rows],
            ["Second", "First"],
        )


if __name__ == "__main__":
    unittest.main()
