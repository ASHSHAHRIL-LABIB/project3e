from tkinter import ttk, messagebox

from database_manager import database_manager


class PatientManagement:
    def build_patients(self):
        form = ttk.Frame(self.patient_tab)
        form.pack(fill="x")
        self.p_name = ttk.Entry(form, width=22)
        self.p_age = ttk.Entry(form, width=8)
        self.p_phone = ttk.Entry(form, width=16)
        for label, entry in (
            ("Name", self.p_name),
            ("Age", self.p_age),
            ("Phone", self.p_phone),
        ):
            ttk.Label(form, text=label).pack(side="left", padx=(0, 4))
            entry.pack(side="left", padx=(0, 10))
        ttk.Button(form, text="Add patient",
                   command=self.add_patient).pack(side="left")
        self.p_tree = self.table(
            self.patient_tab, ("id", "name", "age", "phone")
        )
        self.refresh_patients()

    def add_patient(self):
        name = self.p_name.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Enter the patient's name.")
            return
        try:
            age = int(self.p_age.get()) if self.p_age.get() else None
        except ValueError:
            messagebox.showerror("Invalid age", "Age must be a number.")
            return
        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO patients(name, age, phone) VALUES(?,?,?)",
                (name, age, self.p_phone.get().strip()),
            )
        self.p_name.delete(0, "end")
        self.p_age.delete(0, "end")
        self.p_phone.delete(0, "end")
        self.refresh_patients()
        self.refresh_dispense()

    def refresh_patients(self):
        self.p_tree.delete(*self.p_tree.get_children())
        with database_manager.connect() as db:
            rows = db.execute(
                "SELECT id,name,age,phone FROM patients ORDER BY id DESC"
            )
            for row in rows:
                self.p_tree.insert("", "end", values=row)
