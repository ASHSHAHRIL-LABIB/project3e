from abc import ABC, abstractmethod
from tkinter import ttk, messagebox

from database_manager import database_manager


class LowStockObserver(ABC):
    @abstractmethod
    def update(self, medicine_name, remaining_stock, threshold):
        pass


class LowStockAlertObserver(LowStockObserver):
    def update(self, medicine_name, remaining_stock, threshold):
        messagebox.showwarning(
            "Low stock",
            f"{medicine_name} is below its low-stock limit. "
            f"Remaining stock: {remaining_stock} (limit: {threshold}).",
        )


class LowStockNotifier:
    def __init__(self):
        self._observers = []

    def register(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def unregister(self, observer):
        self._observers.remove(observer)

    def notify(self, medicine_name, remaining_stock, threshold):
        for observer in tuple(self._observers):
            observer.update(medicine_name, remaining_stock, threshold)


class DispensingManagement:
    def search_patient(self, event):
        text = self.d_patient.get().lower()
        matches = [
            f"{patient_id} - {name} - {phone}"
            for patient_id, name, phone in self.patient_rows
            if text in f"{patient_id} - {name} - {phone}".lower()
        ]
        self.d_patient["values"] = matches

    def search_medicine(self, event):
        text = self.d_medicine.get().lower()
        matches = [
            f"{medicine_id} - {name} - {quantity}"
            for medicine_id, name, quantity in self.medicine_rows
            if text in f"{medicine_id} - {name} - {quantity}".lower()
        ]
        self.d_medicine["values"] = matches

    def build_dispense(self):
        form = ttk.Frame(self.dispense_tab)
        form.pack(fill="x", pady=8)
        ttk.Label(form, text="Patient").pack(side="left")
        self.d_patient = ttk.Combobox(form, state="normal", width=24)
        self.d_patient.pack(side="left", padx=6)
        self.d_patient.bind("<KeyRelease>", self.search_patient)
        ttk.Label(form, text="Medicine").pack(side="left")
        self.d_medicine = ttk.Combobox(form, state="normal", width=24)
        self.d_medicine.pack(side="left", padx=6)
        self.d_medicine.bind("<KeyRelease>", self.search_medicine)
        ttk.Label(form, text="Quantity").pack(side="left")
        self.d_qty = ttk.Entry(form, width=6)
        self.d_qty.pack(side="left", padx=6)
        ttk.Button(form, text="Dispense",
                   command=self.dispense).pack(side="left")
        self.v_tree = self.table(
            self.dispense_tab, ("date", "patient", "medicine", "quantity")
        )
        self.refresh_dispense()

    def refresh_dispense(self):
        if not hasattr(self, "d_patient"):
            return
        with database_manager.connect() as db:
            self.patient_rows = db.execute(
                "SELECT id,name,phone FROM patients ORDER BY name"
            ).fetchall()
            self.medicine_rows = db.execute(
                "SELECT id,name,stock FROM medicines "
                "WHERE expiry_date >= date() ORDER BY name"
            ).fetchall()
            self.d_patient["values"] = [
                f"{patient_id} - {name} - {phone}"
                for patient_id, name, phone in self.patient_rows
            ]
            self.d_medicine["values"] = [
                f"{medicine_id} - {name} - {quantity}"
                for medicine_id, name, quantity in self.medicine_rows
            ]
            self.v_tree.delete(*self.v_tree.get_children())
            rows = db.execute("""
                SELECT visits.date, patients.name, medicines.name, visits.quantity
                FROM visits
                JOIN patients ON patients.id=visits.patient_id
                JOIN medicines ON medicines.id=visits.medicine_id
                ORDER BY visits.id DESC
            """)
            for row in rows:
                self.v_tree.insert("", "end", values=row)

    def dispense(self):
        try:
            patient_id = int(self.d_patient.get().split(" - ")[0])
            medicine_id = int(self.d_medicine.get().split(" - ")[0])
            quantity = int(self.d_qty.get())
            if quantity <= 0:
                raise ValueError
        except (ValueError, IndexError):
            messagebox.showerror(
                "Invalid data",
                "Choose a patient and medicine, and enter a positive quantity.",
            )
            return
        with database_manager.connect() as db:
            row = db.execute(
                "SELECT name, stock, threshold FROM medicines WHERE id=?",
                (medicine_id,),
            ).fetchone()
            if not row or row[1] < quantity:
                messagebox.showerror(
                    "Not enough stock",
                    "There is not enough medicine in stock.",
                )
                return
            medicine_name, previous_stock, threshold = row
            remaining_stock = previous_stock - quantity
            db.execute(
                "UPDATE medicines SET stock=stock-? WHERE id=?",
                (quantity, medicine_id),
            )
            db.execute(
                "INSERT INTO visits(patient_id,medicine_id,quantity) "
                "VALUES(?,?,?)",
                (patient_id, medicine_id, quantity),
            )
        self.d_qty.delete(0, "end")
        self.refresh_medicines()
        self.refresh_dispense()
        messagebox.showinfo("Done", "Dispensing recorded.")
        if previous_stock >= threshold and remaining_stock < threshold:
            self.low_stock_notifier.notify(
                medicine_name, remaining_stock, threshold
            )
