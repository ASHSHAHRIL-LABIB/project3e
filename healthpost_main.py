import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import shutil
from tkinter import simpledialog

from database_manager import database_manager
from google_support import BackupRestoreAdapter, GoogleDriveBackupAdapter
from password import hash_password, verify_password


def setup():
    database_manager.initialize()


from patient_management import PatientManagement
from medicine_management import MedicineManagement
from despensing import (
    DispensingManagement,
    LowStockAlertObserver,
    LowStockNotifier,
)


class HealthPost(PatientManagement, MedicineManagement, DispensingManagement):
    def __init__(self, root, backup_adapter=None):
        self.root = root
        self.low_stock_notifier = LowStockNotifier()
        self.low_stock_notifier.register(LowStockAlertObserver())
        self.backup_adapter: BackupRestoreAdapter = (
            backup_adapter if backup_adapter is not None
            else GoogleDriveBackupAdapter()
        )
        root.title("HealthPost Desktop")
        root.geometry("760x480")
        self.register()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def register(self):
        self.clear()
        box = ttk.Frame(self.root, padding=30)
        box.pack(expand=True)
        ttk.Label(box, text="Create Account", font=("Arial", 18)).pack(pady=10)
        ttk.Label(box, text="Admin Password").pack()
        self.reg_admin = ttk.Entry(box, show="*")
        self.reg_admin.pack(pady=4)
        ttk.Label(box, text="Username").pack()
        self.reg_username = ttk.Entry(box)
        self.reg_username.pack(pady=4)
        ttk.Label(box, text="Password").pack()
        self.reg_password = ttk.Entry(box, show="*")
        self.reg_password.pack(pady=4)
        ttk.Label(box, text="Confirm Password").pack()
        self.reg_confirm = ttk.Entry(box, show="*")
        self.reg_confirm.pack(pady=4)
        ttk.Button(box, text="Register",
                   command=self.save_registration).pack(pady=10)
        ttk.Button(box, text="Back to Login", command=self.login).pack()
        ttk.Button(box, text="Clear All Users",
                   command=self.clear_users).pack(pady=5)

    def save_registration(self):
        admin_password = self.reg_admin.get()
        username = self.reg_username.get().strip()
        password = self.reg_password.get()
        confirm = self.reg_confirm.get()

        with database_manager.connect() as db:
            row = db.execute(
                "SELECT password FROM users WHERE username='admin'"
            ).fetchone()

        if not row or not verify_password(admin_password, row[0]):
            messagebox.showerror("Error", "Invalid admin password.")
            return
        if not username or not password:
            messagebox.showerror("Error", "Fill all fields.")
            return
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.")
            return

        try:
            with database_manager.connect() as db:
                db.execute(
                    "INSERT INTO users VALUES (?, ?)",
                    (username, hash_password(password))
                )
            messagebox.showinfo("Success", "Registration successful!")
            self.login()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists.")

    def clear_users(self):
        password = simpledialog.askstring(
            "Master Password", "Enter admin password:", show="*"
        )
        if password is None:
            return

        with database_manager.connect() as db:
            row = db.execute(
                "SELECT password FROM users WHERE username='admin'"
            ).fetchone()
        if not row or not verify_password(password, row[0]):
            messagebox.showerror("Error", "Invalid master password.")
            return
        if not messagebox.askyesno(
            "Confirm", "Delete all registered users except admin?"
        ):
            return
        with database_manager.connect() as db:
            db.execute("DELETE FROM users WHERE username != 'admin'")
        messagebox.showinfo("Success", "All registered users have been deleted.")

    def login(self):
        self.clear()
        box = ttk.Frame(self.root, padding=30)
        box.pack(expand=True)
        ttk.Label(box, text="HealthPost Login", font=("Arial", 18)).pack(pady=10)
        ttk.Label(box, text="Username").pack()
        self.username = ttk.Entry(box)
        self.username.pack(pady=4)
        ttk.Label(box, text="Password").pack()
        self.password = ttk.Entry(box, show="*")
        self.password.pack(pady=4)
        ttk.Button(box, text="Login", command=self.check_login).pack(pady=10)
        ttk.Button(box, text="Register", command=self.register).pack()
        ttk.Label(box, text="First login: admin / admin").pack()

    def check_login(self):
        username = self.username.get()
        password = self.password.get()
        with database_manager.connect() as db:
            row = db.execute(
                "SELECT password FROM users WHERE username=?",
                (username,)
            ).fetchone()
        if row and verify_password(password, row[0]):
            self.main()
            self.root.after(5 * 60 * 1000, self.auto_backup)
        else:
            messagebox.showerror("Login", "Invalid credentials.")

    def main(self):
        self.clear()
        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="HealthPost Desktop",
                  font=("Arial", 16)).pack(side="left")
        ttk.Button(bar, text="Backup", command=self.backup).pack(side="right", padx=3)
        ttk.Button(bar, text="Restore", command=self.restore).pack(side="right", padx=3)
        ttk.Button(bar, text="Google Drive Backup",
                   command=self.backup_adapter.backup).pack(side="right", padx=3)
        ttk.Button(bar, text="Google Drive Restore",
                   command=self.backup_adapter.restore).pack(side="right", padx=3)

        tabs = ttk.Notebook(self.root)
        tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.patient_tab = ttk.Frame(tabs, padding=10)
        self.medicine_tab = ttk.Frame(tabs, padding=10)
        self.dispense_tab = ttk.Frame(tabs, padding=10)
        tabs.add(self.patient_tab, text="Patients")
        tabs.add(self.medicine_tab, text="Medicines")
        tabs.add(self.dispense_tab, text="Dispense")
        self.build_patients()
        self.build_medicines()
        self.build_dispense()

    def table(self, parent, columns):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=10)
        for column in columns:
            tree.heading(column, text=column.title())
            tree.column(column, width=130)
        tree.pack(fill="both", expand=True, pady=8)
        return tree

    def backup(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".db", filetypes=[("Database", "*.db")]
        )
        if path:
            with database_manager.connect() as db:
                db.commit()
            shutil.copyfile(database_manager.db_path, path)
            messagebox.showinfo("Backup", "Backup saved.")

    def restore(self):
        path = filedialog.askopenfilename(filetypes=[("Database", "*.db")])
        if path and messagebox.askyesno(
            "Restore", "Replace current records with this backup?"
        ):
            try:
                test = sqlite3.connect(path)
                test.execute("SELECT name FROM sqlite_master")
                test.close()
                shutil.copyfile(path, database_manager.db_path)
                messagebox.showinfo(
                    "Restore", "Restart the application to use restored records."
                )
            except sqlite3.Error:
                messagebox.showerror(
                    "Restore failed", "That file is not a valid SQLite database."
                )

    def auto_backup(self):
        self.backup_adapter.backup(show_message=False)
        self.root.after(5 * 60 * 1000, self.auto_backup)


if __name__ == "__main__":
    setup()
    root = tk.Tk()
    HealthPost(root)
    root.mainloop()
