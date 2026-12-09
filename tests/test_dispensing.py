import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from database_manager import database_manager
from despensing import LowStockNotifier


class Entry:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def delete(self, *_args):
        self.value = ""


class Combo:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def __getitem__(self, _key):
        return None

    def __setitem__(self, _key, _value):
        pass


class DispensingManagementTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = database_manager.db_path
        self.temp_dir = tempfile.TemporaryDirectory()
        database_manager.db_path = os.path.join(
            self.temp_dir.name, "test_healthpost.db"
        )
        database_manager.initialize()

        from despensing import DispensingManagement

        self.subject = DispensingManagement()
        self.subject.d_patient = Combo("1 - Alice - 123")
        self.subject.d_medicine = Combo("1 - Aspirin - 10")
        self.subject.d_qty = Entry("3")
        self.subject.refresh_medicines = Mock()
        self.subject.refresh_dispense = Mock()
        self.subject.low_stock_notifier = LowStockNotifier()

        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO patients(id,name,phone) VALUES(?,?,?)",
                (1, "Alice", "123"),
            )
            db.execute(
                "INSERT INTO medicines"
                "(id,name,stock,threshold,price) VALUES(?,?,?,?,?)",
                (1, "Aspirin", 10, 8, 5.0),
            )

    def tearDown(self):
        database_manager.db_path = self.original_db_path
        self.temp_dir.cleanup()

    @patch("despensing.messagebox")
    def test_dispense_updates_stock_and_records_visit(self, messagebox):
        self.subject.dispense()

        with database_manager.connect() as db:
            stock = db.execute(
                "SELECT stock FROM medicines WHERE id=1"
            ).fetchone()[0]
            visit = db.execute(
                "SELECT patient_id,medicine_id,quantity FROM visits"
            ).fetchone()

        self.assertEqual(stock, 7)
        self.assertEqual(visit, (1, 1, 3))
        messagebox.showinfo.assert_called_once_with("Done", "Dispensing recorded.")

    @patch("despensing.messagebox")
    def test_dispense_rejects_quantity_above_stock(self, messagebox):
        self.subject.d_qty.value = "11"

        self.subject.dispense()

        with database_manager.connect() as db:
            stock = db.execute(
                "SELECT stock FROM medicines WHERE id=1"
            ).fetchone()[0]
            visit_count = db.execute(
                "SELECT COUNT(*) FROM visits"
            ).fetchone()[0]

        self.assertEqual(stock, 10)
        self.assertEqual(visit_count, 0)
        messagebox.showerror.assert_called_once_with(
            "Not enough stock",
            "There is not enough medicine in stock.",
        )

    @patch("despensing.messagebox")
    def test_dispense_rejects_non_positive_quantity(self, messagebox):
        self.subject.d_qty.value = "0"

        self.subject.dispense()

        messagebox.showerror.assert_called_once()


class LowStockNotifierTests(unittest.TestCase):
    def test_register_notify_and_unregister_observer(self):
        notifier = LowStockNotifier()
        observer = Mock()
        notifier.register(observer)

        notifier.notify("Aspirin", 7, 8)

        observer.update.assert_called_once_with("Aspirin", 7, 8)

        notifier.unregister(observer)
        notifier.notify("Aspirin", 6, 8)

        observer.update.assert_called_once()

    def test_register_does_not_duplicate_observer(self):
        notifier = LowStockNotifier()
        observer = Mock()

        notifier.register(observer)
        notifier.register(observer)
        notifier.notify("Aspirin", 7, 8)

        observer.update.assert_called_once()


if __name__ == "__main__":
    unittest.main()
