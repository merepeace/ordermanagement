import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import threading
import time
import random
import csv
from datetime import datetime

DB = "warehouse.db"

# ================= DATABASE =================
def setup_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        product TEXT,
        qty INTEGER,
        priority INTEGER,
        status TEXT,
        location TEXT,
        created TEXT,
        processing_start TEXT,
        completion_time TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS agvs(
        id INTEGER PRIMARY KEY,
        status TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        time TEXT,
        message TEXT
    )
    """)

    c.execute("SELECT COUNT(*) FROM agvs")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO agvs VALUES(1,'idle')")
        c.execute("INSERT INTO agvs VALUES(2,'idle')")

    conn.commit()
    conn.close()


# ================= LOGGING =================
def log(msg):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO logs(time,message) VALUES(?,?)",
              (datetime.now().isoformat(), msg))
    conn.commit()
    conn.close()


# ================= LOCATION PARSER =================
def parse_location(val):
    v = val.lower().strip()
    if v in ["a", "zone a"]: return "Zone A"
    if v in ["b", "zone b"]: return "Zone B"
    if v in ["c", "zone c"]: return "Zone C"
    return None


# ================= EXPORT =================
def export_csv():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM orders")
    rows = c.fetchall()
    headers = [i[0] for i in c.description]

    filename = f"orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    conn.close()
    messagebox.showinfo("Export", f"CSV saved: {filename}")


def export_txt():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM orders")
    rows = c.fetchall()

    filename = f"orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

    with open(filename, "w") as f:
        for r in rows:
            f.write(str(r) + "\n")

    conn.close()
    messagebox.showinfo("Export", f"TXT saved: {filename}")


def export_logs():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM logs")
    rows = c.fetchall()

    filename = f"logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

    with open(filename, "w") as f:
        for r in rows:
            f.write(f"{r[1]} - {r[2]}\n")

    conn.close()
    messagebox.showinfo("Export", f"Logs saved: {filename}")


# ================= MAIN APP =================
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Warehouse Management System - Pro")
        self.root.geometry("850x520")

        self.build_ui()
        self.refresh()

        threading.Thread(target=self.wms, daemon=True).start()

    # ---------------- UI ----------------
    def build_ui(self):

        frame = tk.LabelFrame(self.root, text="Create Order")
        frame.pack(fill="x")

        self.name = tk.Entry(frame)
        self.product = tk.Entry(frame)
        self.qty = tk.Entry(frame)

        self.priority = ttk.Combobox(frame, values=[1,2,3,4,5], state="readonly")
        self.priority.set(1)

        self.location = ttk.Combobox(frame, values=["A", "B", "C"], state="readonly")
        self.location.set("A")

        tk.Label(frame, text="Name").grid(row=0,column=0)
        self.name.grid(row=0,column=1)

        tk.Label(frame, text="Product").grid(row=1,column=0)
        self.product.grid(row=1,column=1)

        tk.Label(frame, text="Qty").grid(row=2,column=0)
        self.qty.grid(row=2,column=1)

        tk.Label(frame, text="Priority").grid(row=3,column=0)
        self.priority.grid(row=3,column=1)

        tk.Label(frame, text="Location").grid(row=4,column=0)
        self.location.grid(row=4,column=1)

        tk.Button(frame, text="Create Order", command=self.create).grid(row=5,column=0,columnspan=2)

        # EXPORT BUTTONS
        btn = tk.Frame(self.root)
        btn.pack(fill="x")

        tk.Button(btn, text="Export CSV", command=export_csv).pack(side="left")
        tk.Button(btn, text="Export TXT", command=export_txt).pack(side="left")
        tk.Button(btn, text="Export Logs", command=export_logs).pack(side="left")

        # TABLE
        self.tree = ttk.Treeview(
            self.root,
            columns=("id","name","status","created","start","end"),
            show="headings"
        )

        for c in self.tree["columns"]:
            self.tree.heading(c, text=c)

        self.tree.pack(fill="both", expand=True)

    # ---------------- CLEAR (NEW UPGRADE) ----------------
    def clear_fields(self):
        self.name.delete(0, tk.END)
        self.product.delete(0, tk.END)
        self.qty.delete(0, tk.END)

        self.priority.set(1)
        self.location.set("A")

        # ⭐ OPTIONAL UPGRADE: auto focus
        self.name.focus()

    # ---------------- CREATE ORDER ----------------
    def create(self):
        try:
            name = self.name.get().strip()
            product = self.product.get().strip()
            qty = int(self.qty.get())
            priority = int(self.priority.get())
            loc = parse_location(self.location.get())

            if not name or not product:
                raise ValueError("Empty fields")
            if qty <= 0:
                raise ValueError("Invalid quantity")
            if not loc:
                raise ValueError("Invalid location")

            now = datetime.now().isoformat()

            conn = sqlite3.connect(DB)
            c = conn.cursor()

            c.execute("""
            INSERT INTO orders(name,product,qty,priority,status,location,created,processing_start,completion_time)
            VALUES(?,?,?,?,?,?,?,?,?)
            """, (name,product,qty,priority,"pending",loc,now,None,None))

            conn.commit()
            conn.close()

            log(f"Order created: {name}")

            self.clear_fields()   # ⭐ IMPORTANT UPGRADE ADDED HERE
            self.refresh()

        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------------- REFRESH ----------------
    def refresh(self):
        conn = sqlite3.connect(DB)
        c = conn.cursor()

        c.execute("SELECT id,name,status,created,processing_start,completion_time FROM orders")

        self.tree.delete(*self.tree.get_children())

        for r in c.fetchall():
            self.tree.insert("", "end", values=r)

        conn.close()

        self.root.after(2000, self.refresh)

    # ---------------- WMS ENGINE ----------------
    def wms(self):
        while True:
            conn = sqlite3.connect(DB)
            c = conn.cursor()

            c.execute("SELECT id FROM orders WHERE status='pending' LIMIT 1")
            order = c.fetchone()

            c.execute("SELECT id FROM agvs WHERE status='idle' LIMIT 1")
            agv = c.fetchone()

            if order and agv:
                oid = order[0]
                aid = agv[0]

                start = datetime.now().isoformat()

                c.execute("""
                UPDATE orders
                SET status='in_progress', processing_start=?
                WHERE id=?
                """, (start, oid))

                c.execute("UPDATE agvs SET status='busy' WHERE id=?", (aid,))

                conn.commit()

                threading.Thread(target=self.deliver, args=(oid,aid), daemon=True).start()

            conn.close()
            time.sleep(2)

    # ---------------- DELIVERY ----------------
    def deliver(self, oid, aid):
        time.sleep(random.randint(3,6))

        conn = sqlite3.connect(DB)
        c = conn.cursor()

        status = "done" if random.random() > 0.2 else "failed"
        end = datetime.now().isoformat()

        c.execute("""
        UPDATE orders
        SET status=?, completion_time=?
        WHERE id=?
        """, (status, end, oid))

        c.execute("UPDATE agvs SET status='idle' WHERE id=?", (aid,))

        conn.commit()
        conn.close()


# ================= RUN =================
if __name__ == "__main__":
    setup_db()
    root = tk.Tk()
    App(root)
    root.mainloop()