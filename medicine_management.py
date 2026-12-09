from tkinter import ttk, messagebox

from database_manager import database_manager


class MedicineManagement:
    def build_medicines(self):
        form = ttk.Frame(self.medicine_tab)
        form.pack(fill="x")
        self.m_name = ttk.Entry(form, width=25)
        self.m_stock = ttk.Entry(form, width=8)
        self.m_threshold = ttk.Entry(form, width=8)
        self.m_stock.insert(0, "0")
        self.m_threshold.insert(0, "10")
        self.m_price = ttk.Entry(form, width=8)
        self.m_price.insert(0, "0")
        self.m_expiry = ttk.Entry(form, width=12)
        self.m_generic = ttk.Entry(form, width=20)
        for label, entry in (
            ("Medicine", self.m_name),
            ("Stock", self.m_stock),
            ("Low-stock limit", self.m_threshold),
            ("Price", self.m_price),
            ("Expiry (YYYY-MM-DD)", self.m_expiry),
            ("Generic name", self.m_generic),
        ):
            ttk.Label(form, text=label).pack(side="left", padx=(0, 4))
            entry.pack(side="left", padx=(0, 10))
        ttk.Button(form, text="Add medicine",
                   command=self.add_medicine).pack(side="left")
        self.m_tree = self.table(
            self.medicine_tab,
            ("id", "name", "stock", "threshold", "price",
             "expiry_date", "generic_name"),
        )
        self.refresh_medicines()

    def add_medicine(self):
        name = self.m_name.get().strip()
        try:
            stock = int(self.m_stock.get())
            threshold = int(self.m_threshold.get())
            price = float(self.m_price.get())
            expiry = self.m_expiry.get().strip()
            generic = self.m_generic.get().strip()
            if not name or stock < 0 or threshold < 0 or price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid data",
                "Enter a name and non-negative whole numbers.",
            )
            return
        with database_manager.connect() as db:
            db.execute(
                "INSERT INTO medicines"
                "(name,stock,threshold,price,expiry_date,generic_name) "
                "VALUES(?,?,?,?,?,?)",
                (name, stock, threshold, price, expiry, generic),
            )
        self.m_name.delete(0, "end")
        self.refresh_medicines()
        self.refresh_dispense()

    def refresh_medicines(self):
        self.m_tree.delete(*self.m_tree.get_children())
        with database_manager.connect() as db:
            rows = db.execute(
                "SELECT id,name,stock,threshold,price,expiry_date,generic_name "
                "FROM medicines ORDER BY name"
            )
            for row in rows:
                status = " LOW STOCK" if row[2] <= row[3] else ""
                self.m_tree.insert(
                    "", "end",
                    values=(row[0], row[1] + status, row[2], row[3],
                            row[4], row[5], row[6]),
                )
