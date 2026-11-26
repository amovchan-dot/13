import io
import os
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


class DataModuleDB:

    def __init__(self, db_path: str = "lab13_ado_analog.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self._create_tables()
        self._seed_data()

    def _create_tables(self):
        self.conn.executescript("""
            -- Таблиця 1 (Основне завдання): Студенти групи + BLOB для фото
            CREATE TABLE IF NOT EXISTS students (
                code INTEGER PRIMARY KEY AUTOINCREMENT,
                last_name TEXT NOT NULL,
                first_name TEXT NOT NULL,
                middle_name TEXT NOT NULL,
                birth_date TEXT NOT NULL,
                group_code TEXT NOT NULL,
                photo_blob BLOB
            );

            -- Таблиці 2-4 (Додаткове завдання): Реляційна БД «Пункт прокату» (1:M)
            CREATE TABLE IF NOT EXISTS cassettes (
                cassette_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                genre TEXT NOT NULL,
                price_per_day REAL NOT NULL,
                description_memo TEXT
            );

            CREATE TABLE IF NOT EXISTS clients (
                client_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                client_info_memo TEXT
            );

            CREATE TABLE IF NOT EXISTS rental_records (
                oper_id INTEGER PRIMARY KEY AUTOINCREMENT,
                cassette_id INTEGER NOT NULL,
                client_id INTEGER NOT NULL,
                issue_date TEXT NOT NULL,
                return_due_date TEXT NOT NULL,
                copies_count INTEGER DEFAULT 1,
                is_returned INTEGER DEFAULT 0,
                FOREIGN KEY (cassette_id) REFERENCES cassettes(cassette_id),
                FOREIGN KEY (client_id) REFERENCES clients(client_id)
            );
        """)
        self.conn.commit()

    def _seed_data(self):
        cur = self.conn.cursor()
        if cur.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO students (last_name, first_name, middle_name, birth_date, group_code) VALUES (?, ?, ?, ?, ?)",
                [
                    ("Мовчан", "Арсеній", "Максимович", "14.05.2005", "Ік-51"),
                    ("Коваленко", "Ірина", "Олегівна", "22.09.2005", "Ік-51"),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM cassettes").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO cassettes (title, genre, price_per_day, description_memo) VALUES (?, ?, ?, ?)",
                [
                    ("Матриця", "Наукова фантастика", 45.0, "Культовий кіберпанк-фільм про віртуальну реальність та двійковий код."),
                    ("Гра в імітацію", "Біографічна драма", 50.0, "Історія створення обчислювальної машини Алана Тюрінга."),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO clients (full_name, client_info_memo) VALUES (?, ?)",
                [
                    ("Петренко Сергій Іванович", "м. Київ, вул. Політехнічна, 14, тел. +380501112233"),
                    ("Сидоренко Олена Петрівна", "м. Київ, просп. Берестейський, 37, тел. +380674445566"),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM rental_records").fetchone()[0] == 0:
            cur.executemany(
                """INSERT INTO rental_records
                   (cassette_id, client_id, issue_date, return_due_date, copies_count, is_returned)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [
                    (1, 1, "2026-11-20", "2026-11-25", 1, 0),
                    (2, 2, "2026-11-22", "2026-11-27", 2, 1),
                ],
            )
        self.conn.commit()


class Lab13DatabaseApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ЛПР №13 — Розробка додатка управління реляційною БД (Python + SQLite)")
        self.geometry("1040x640")

        self.dm = DataModuleDB()
        self.selected_student_id = None
        self.loaded_photo_bytes = None

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.tab_students = ttk.Frame(notebook)
        self.tab_rental = ttk.Frame(notebook)
        notebook.add(self.tab_students, text=" 1. БД «Студенти групи» (BLOB фото) ")
        notebook.add(self.tab_rental, text=" 2. Реляційна БД «Пункт прокату» (1:M та Lookup) ")

        self._build_students_tab()
        self._build_rental_tab()


    def _build_students_tab(self):
        left = ttk.Frame(self.tab_students)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        cols = ("code", "last_name", "first_name", "middle_name", "birth_date", "group_code", "has_photo")
        self.stud_tree = ttk.Treeview(left, columns=cols, show="headings", height=15)
        headers = {
            "code": "Код",
            "last_name": "Прізвище",
            "first_name": "Ім'я",
            "middle_name": "По батькові",
            "birth_date": "Дата нар.",
            "group_code": "Група",
            "has_photo": "Фото (BLOB)",
        }
        widths = {"code": 45, "last_name": 120, "first_name": 100, "middle_name": 120, "birth_date": 95, "group_code": 70, "has_photo": 90}
        for c in cols:
            self.stud_tree.heading(c, text=headers[c])
            self.stud_tree.column(c, width=widths[c], anchor=tk.CENTER)
        self.stud_tree.pack(fill=tk.BOTH, expand=True)
        self.stud_tree.bind("<<TreeviewSelect>>", self._on_student_select)

        form = ttk.LabelFrame(left, text="Додавання нового студента")
        form.pack(fill=tk.X, pady=8)

        self.st_vars = {k: tk.StringVar() for k in ("last", "first", "mid", "dob", "grp")}
        self.st_vars["grp"].set("Ік-51")
        labels = [("Прізвище:", "last"), ("Ім'я:", "first"), ("По батькові:", "mid"), ("Дата нар.:", "dob"), ("Група:", "grp")]
        for idx, (lbl, key) in enumerate(labels):
            ttk.Label(form, text=lbl).grid(row=0, column=idx * 2, padx=4, pady=6)
            ttk.Entry(form, textvariable=self.st_vars[key], width=12).grid(row=0, column=idx * 2 + 1, padx=4)

        ttk.Button(form, text="+ Додати запис", command=self._add_student).grid(row=1, column=0, columnspan=3, pady=6)
        ttk.Button(form, text="Видалити обраний", command=self._delete_student).grid(row=1, column=3, columnspan=3, pady=6)

        right = ttk.LabelFrame(self.tab_students, text="Фотографія (Поле об'єкта BLOB)")
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        self.photo_canvas = tk.Canvas(right, width=220, height=240, bg="#f1f5f9", relief=tk.SUNKEN, bd=1)
        self.photo_canvas.pack(padx=12, pady=12)
        self.photo_img_ref = None

        ttk.Button(right, text="Завантажити фото (.png/.gif)", width=26, command=self._load_photo_file).pack(pady=4)
        ttk.Button(right, text="Зберегти фото у БД", width=26, command=self._save_photo_to_db).pack(pady=4)

        self._refresh_students()

    def _refresh_students(self):
        for item in self.stud_tree.get_children():
            self.stud_tree.delete(item)
        rows = self.dm.conn.execute("SELECT * FROM students").fetchall()
        for r in rows:
            blob_status = "Є фото" if r["photo_blob"] else "Немає"
            self.stud_tree.insert(
                "", tk.END,
                values=(r["code"], r["last_name"], r["first_name"], r["middle_name"], r["birth_date"], r["group_code"], blob_status)
            )

    def _on_student_select(self, _event=None):
        sel = self.stud_tree.selection()
        if not sel:
            return
        vals = self.stud_tree.item(sel[0], "values")
        self.selected_student_id = int(vals[0])
        row = self.dm.conn.execute("SELECT photo_blob FROM students WHERE code = ?", (self.selected_student_id,)).fetchone()
        self.photo_canvas.delete("all")
        if row and row["photo_blob"]:
            try:
                img = tk.PhotoImage(data=row["photo_blob"])
                self.photo_img_ref = img
                self.photo_canvas.create_image(110, 120, image=img)
            except Exception:
                self.photo_canvas.create_text(110, 120, text="BLOB-дані збережено\n(формат не підтримується Tk)", justify=tk.CENTER)
        else:
            self.photo_canvas.create_text(110, 120, text="Фото відсутнє", fill="#64748b")

    def _load_photo_file(self):
        path = filedialog.askopenfilename(filetypes=[("Зображення PNG/GIF", "*.png *.gif")])
        if not path:
            return
        with open(path, "rb") as f:
            self.loaded_photo_bytes = f.read()
        img = tk.PhotoImage(data=self.loaded_photo_bytes)
        self.photo_img_ref = img
        self.photo_canvas.delete("all")
        self.photo_canvas.create_image(110, 120, image=img)

    def _save_photo_to_db(self):
        if self.selected_student_id is None or not self.loaded_photo_bytes:
            messagebox.showwarning("Увага", "Оберіть студента в таблиці та завантажте файл зображення.")
            return
        self.dm.conn.execute("UPDATE students SET photo_blob = ? WHERE code = ?", (self.loaded_photo_bytes, self.selected_student_id))
        self.dm.conn.commit()
        self._refresh_students()
        messagebox.showinfo("Успіх", "Фотографію успішно збережено в BLOB-поле бази даних.")

    def _add_student(self):
        v = {k: var.get().strip() for k, var in self.st_vars.items()}
        if not v["last"] or not v["first"]:
            messagebox.showwarning("Помилка", "Заповніть прізвище та ім'я студента.")
            return
        self.dm.conn.execute(
            "INSERT INTO students (last_name, first_name, middle_name, birth_date, group_code) VALUES (?, ?, ?, ?, ?)",
            (v["last"], v["first"], v["mid"], v["dob"] or "01.01.2005", v["grp"] or "Ік-51"),
        )
        self.dm.conn.commit()
        self._refresh_students()

    def _delete_student(self):
        if self.selected_student_id is None:
            return
        self.dm.conn.execute("DELETE FROM students WHERE code = ?", (self.selected_student_id,))
        self.dm.conn.commit()
        self.selected_student_id = None
        self._refresh_students()


    def _build_rental_tab(self):
        top_tables = ttk.Frame(self.tab_rental)
        top_tables.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)


        f_cas = ttk.LabelFrame(top_tables, text="Таблиця «Касети» (Головна)")
        f_cas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        self.cas_tree = ttk.Treeview(f_cas, columns=("id", "title", "genre", "price"), show="headings", height=6)
        for col, title, w in [("id", "Код", 40), ("title", "Найменування", 140), ("genre", "Тип", 120), ("price", "Ціна", 60)]:
            self.cas_tree.heading(col, text=title)
            self.cas_tree.column(col, width=w, anchor=tk.CENTER)
        self.cas_tree.pack(fill=tk.X, padx=6, pady=4)
        self.cas_tree.bind("<<TreeviewSelect>>", self._on_cassette_select)

        ttk.Label(f_cas, text="Інформація про касету (аналог DBMemo):").pack(anchor=tk.W, padx=6)
        self.cas_memo = tk.Text(f_cas, height=3, font=("Segoe UI", 9), state=tk.DISABLED, bg="#f8fafc")
        self.cas_memo.pack(fill=tk.X, padx=6, pady=4)

        f_cli = ttk.LabelFrame(top_tables, text="Таблиця «Клієнти» (Головна)")
        f_cli.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        self.cli_tree = ttk.Treeview(f_cli, columns=("id", "fio"), show="headings", height=6)
        self.cli_tree.heading("id", text="Код клієнта")
        self.cli_tree.heading("fio", text="ПІБ клієнта")
        self.cli_tree.column("id", width=80, anchor=tk.CENTER)
        self.cli_tree.column("fio", width=260)
        self.cli_tree.pack(fill=tk.X, padx=6, pady=4)
        self.cli_tree.bind("<<TreeviewSelect>>", self._on_client_select)

        ttk.Label(f_cli, text="Інформація про клієнта (аналог DBMemo):").pack(anchor=tk.W, padx=6)
        self.cli_memo = tk.Text(f_cli, height=3, font=("Segoe UI", 9), state=tk.DISABLED, bg="#f8fafc")
        self.cli_memo.pack(fill=tk.X, padx=6, pady=4)

        bottom_rent = ttk.LabelFrame(self.tab_rental, text="Підпорядкована таблиця «Пункт прокату» (відображення Lookup-полів)")
        bottom_rent.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        r_cols = ("oper_id", "cassette_lookup", "client_lookup", "issue", "due", "copies", "returned")
        self.rent_tree = ttk.Treeview(bottom_rent, columns=r_cols, show="headings", height=6)
        r_headers = {
            "oper_id": "Код опер.",
            "cassette_lookup": "Касета (Lookup)",
            "client_lookup": "Клієнт (Lookup)",
            "issue": "Дата видачі",
            "due": "Дата прийому",
            "copies": "Кількість",
            "returned": "Повернено",
        }
        for c in r_cols:
            self.rent_tree.heading(c, text=r_headers[c])
            self.rent_tree.column(c, width=130, anchor=tk.CENTER)
        self.rent_tree.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        add_rent = ttk.Frame(bottom_rent)
        add_rent.pack(fill=tk.X, padx=6, pady=6)

        ttk.Label(add_rent, text="Оберіть касету (Lookup):").pack(side=tk.LEFT, padx=4)
        self.rent_cas_combo = ttk.Combobox(add_rent, state="readonly", width=24)
        self.rent_cas_combo.pack(side=tk.LEFT, padx=4)

        ttk.Label(add_rent, text="Оберіть клієнта (Lookup):").pack(side=tk.LEFT, padx=4)
        self.rent_cli_combo = ttk.Combobox(add_rent, state="readonly", width=26)
        self.rent_cli_combo.pack(side=tk.LEFT, padx=4)

        ttk.Button(add_rent, text="Оформити видачу", command=self._add_rental_record).pack(side=tk.LEFT, padx=10)

        self._refresh_rental_tables()

    def _refresh_rental_tables(self):
        for tree in (self.cas_tree, self.cli_tree, self.rent_tree):
            for item in tree.get_children():
                tree.delete(item)

        cassettes = self.dm.conn.execute("SELECT * FROM cassettes").fetchall()
        self.cas_lookup_map = {}
        for c in cassettes:
            self.cas_tree.insert("", tk.END, values=(c["cassette_id"], c["title"], c["genre"], c["price_per_day"]))
            label = f"{c['cassette_id']}: {c['title']}"
            self.cas_lookup_map[label] = c["cassette_id"]
        self.rent_cas_combo["values"] = list(self.cas_lookup_map.keys())
        if self.cas_lookup_map:
            self.rent_cas_combo.current(0)

        clients = self.dm.conn.execute("SELECT * FROM clients").fetchall()
        self.cli_lookup_map = {}
        for cl in clients:
            self.cli_tree.insert("", tk.END, values=(cl["client_id"], cl["full_name"]))
            label = f"{cl['client_id']}: {cl['full_name']}"
            self.cli_lookup_map[label] = cl["client_id"]
        self.rent_cli_combo["values"] = list(self.cli_lookup_map.keys())
        if self.cli_lookup_map:
            self.rent_cli_combo.current(0)

        rentals = self.dm.conn.execute("""
            SELECT r.oper_id, c.title AS cassette_title, cl.full_name AS client_name,
                   r.issue_date, r.return_due_date, r.copies_count, r.is_returned
            FROM rental_records r
            JOIN cassettes c ON r.cassette_id = c.cassette_id
            JOIN clients cl ON r.client_id = cl.client_id
            ORDER BY r.oper_id
        """).fetchall()
        for r in rentals:
            ret_txt = "Так" if r["is_returned"] else "Ні"
            self.rent_tree.insert(
                "", tk.END,
                values=(r["oper_id"], r["cassette_title"], r["client_name"], r["issue_date"], r["return_due_date"], r["copies_count"], ret_txt)
            )

    def _on_cassette_select(self, _event=None):
        sel = self.cas_tree.selection()
        if not sel:
            return
        cid = int(self.cas_tree.item(sel[0], "values")[0])
        row = self.dm.conn.execute("SELECT description_memo FROM cassettes WHERE cassette_id = ?", (cid,)).fetchone()
        self.cas_memo.config(state=tk.NORMAL)
        self.cas_memo.delete("1.0", tk.END)
        self.cas_memo.insert(tk.END, row["description_memo"] or "")
        self.cas_memo.config(state=tk.DISABLED)

    def _on_client_select(self, _event=None):
        sel = self.cli_tree.selection()
        if not sel:
            return
        clid = int(self.cli_tree.item(sel[0], "values")[0])
        row = self.dm.conn.execute("SELECT client_info_memo FROM clients WHERE client_id = ?", (clid,)).fetchone()
        self.cli_memo.config(state=tk.NORMAL)
        self.cli_memo.delete("1.0", tk.END)
        self.cli_memo.insert(tk.END, row["client_info_memo"] or "")
        self.cli_memo.config(state=tk.DISABLED)

    def _add_rental_record(self):
        cas_key = self.rent_cas_combo.get()
        cli_key = self.rent_cli_combo.get()
        if not cas_key or not cli_key:
            return
        self.dm.conn.execute(
            """INSERT INTO rental_records (cassette_id, client_id, issue_date, return_due_date, copies_count, is_returned)
               VALUES (?, ?, '2026-11-26', '2026-12-03', 1, 0)""",
            (self.cas_lookup_map[cas_key], self.cli_lookup_map[cli_key]),
        )
        self.dm.conn.commit()
        self._refresh_rental_tables()


if __name__ == "__main__":
    app = Lab13DatabaseApp()
    app.mainloop()