"""Графический интерфейс мини-системы бронирования на Tkinter."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

import backend
from models.booking import Booking
from models.tables import Table
from models.user import User
from postgres_driver import PostgreSQLDriver


DATE_FORMAT = "%Y-%m-%d %H:%M"
STATUSES = ("pending", "confirmed", "cancelled", "completed")


class BookingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система бронирования ресторана")
        self.geometry("1020x700")
        self.minsize(720, 540)
        self.configure(bg="#f4f6f8")
        self._style()
        header = ttk.Frame(self, padding=(22, 18, 22, 10))
        header.pack(fill="x")
        ttk.Label(header, text="Бронирование ресторана", style="Title.TLabel").pack(side="left")

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(4, 18))
        self.pages = {}
        self.guest_page = GuestBookingTab(self.tabs)
        self.tabs.add(self.guest_page, text="Забронировать стол")
        self.pages["users"] = EntityTab(self.tabs, "users")
        self.pages["tables"] = EntityTab(self.tabs, "tables")
        self.pages["bookings"] = EntityTab(self.tabs, "bookings")
        self.tabs.add(self.pages["users"], text="Клиенты · управление")
        self.tabs.add(self.pages["tables"], text="Столы · управление")
        self.tabs.add(self.pages["bookings"], text="Брони · управление")
        self.tabs.bind("<<NotebookTabChanged>>", self._tab_changed)
        self.bind_all("<MouseWheel>", self._mousewheel)
        self.bind_all("<Button-4>", self._mousewheel)
        self.bind_all("<Button-5>", self._mousewheel)
        try:
            backend.create_tables()
        except Exception as exc:
            startup_error = str(exc)
            self.after(250, lambda error=startup_error: self.show_error(error))
        self.refresh_all()

    def _tab_changed(self, _event=None):
        if self.tabs.select() == str(self.guest_page):
            self.guest_page.refresh_tables()

    def _mousewheel(self, event):
        """Scroll the table under the pointer or the active tab's content."""
        if getattr(event, "num", None) == 4:
            steps = -1
        elif getattr(event, "num", None) == 5:
            steps = 1
        else:
            delta = getattr(event, "delta", 0)
            steps = -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)

        try:
            hovered = self.winfo_containing(event.x_root, event.y_root)
            if hovered is not None and hovered.winfo_class() == "Treeview":
                hovered.yview_scroll(steps, "units")
                return "break"
            current = self.tabs.nametowidget(self.tabs.select())
            canvas = getattr(current, "canvas", None)
            if canvas is not None:
                canvas.yview_scroll(steps, "units")
        except (tk.TclError, KeyError):
            pass
        return "break"

    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background="#f4f6f8")
        style.configure("TLabel", background="#f4f6f8", foreground="#243247")
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), foreground="#17324d")
        style.configure("TButton", padding=(10, 6))
        style.configure("Accent.TButton", background="#176b87", foreground="white")
        style.configure("Treeview", rowheight=29, background="white", fieldbackground="white")
        style.map("Treeview", background=[("selected", "#176b87")], foreground=[("selected", "white")])
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), padding=7)
        style.configure("TLabelframe", background="#f4f6f8")
        style.configure("TLabelframe.Label", background="#f4f6f8", font=("Segoe UI", 10, "bold"))

    def refresh_all(self):
        self.guest_page.refresh_tables()
        for page in self.pages.values():
            page.refresh(silent=True)

    @staticmethod
    def show_error(exc):
        messagebox.showerror("Ошибка", str(exc))


class GuestBookingTab(ttk.Frame):
    """Упрощённая форма бронирования: один шаг для гостя."""

    def __init__(self, parent):
        super().__init__(parent, padding=0)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg="#f4f6f8")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        content = ttk.Frame(self, padding=14)
        content_id = self.canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda _event: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(
            content_id, width=event.width))
        card = ttk.Frame(content, padding=14)
        card.pack(fill="x", anchor="n")
        ttk.Label(card, text="Ждём вас в ресторане", style="Title.TLabel").pack(anchor="w")
        ttk.Label(card, text="Оставьте контакты, выберите время и стол. Мы проверим его доступность при бронировании.",
                  wraplength=760).pack(anchor="w", pady=(3, 10))

        form = ttk.LabelFrame(card, text="Детали визита", padding=10)
        form.pack(fill="x")
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        self.name = self._entry(form, "Ваше имя", 0, 0)
        self.phone = self._entry(form, "Телефон", 0, 1)
        self.email = self._entry(form, "Электронная почта", 1, 0)
        self.guests = self._entry(form, "Количество гостей", 1, 1)
        self.guests.insert(0, "2")
        self.starts = self._entry(form, "Дата и время (ГГГГ-ММ-ДД ЧЧ:ММ)", 2, 0)
        self.starts.master.grid_configure(columnspan=2)
        now = datetime.now().replace(second=0, microsecond=0)
        start = now.replace(minute=0) + timedelta(hours=1)
        self.starts.insert(0, start.strftime(DATE_FORMAT))
        form.columnconfigure(0, weight=1)

        choices = ttk.LabelFrame(card, text="Выберите стол", padding=12)
        choices.pack(fill="x", pady=(8, 0))
        choices.columnconfigure(0, weight=1)
        self.tables_tree = ttk.Treeview(
            choices, columns=("number", "capacity", "location", "smoking", "view"),
            show="headings", height=3, selectmode="browse",
        )
        for key, title in (("number", "Стол"), ("capacity", "Мест"), ("location", "Расположение"),
                           ("smoking", "Можно курить"), ("view", "Есть вид")):
            self.tables_tree.heading(key, text=title)
        self.tables_tree.column("number", width=75, anchor="center", stretch=False)
        self.tables_tree.column("capacity", width=75, anchor="center", stretch=False)
        self.tables_tree.column("location", width=180, anchor="w")
        self.tables_tree.column("smoking", width=115, anchor="center", stretch=False)
        self.tables_tree.column("view", width=90, anchor="center", stretch=False)
        self.tables_tree.grid(row=0, column=0, sticky="ew")
        scrollbar = ttk.Scrollbar(choices, orient="vertical", command=self.tables_tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tables_tree.configure(yscrollcommand=scrollbar.set)
        ttk.Label(choices, text="Нажмите на строку, чтобы выбрать стол. Доступность проверится при бронировании.",
                  foreground="#718096").grid(row=1, column=0, sticky="w", pady=(5, 0))

        self.status = tk.StringVar(value="Бронь оформится сразу после нажатия кнопки.")
        ttk.Label(card, textvariable=self.status, wraplength=760, foreground="#526579").pack(
            anchor="w", pady=(8, 6))
        actions = ttk.Frame(card)
        actions.pack(anchor="w")
        ttk.Button(actions, text="Проверить доступность", command=self.check_availability).pack(
            side="left", padx=(0, 8), ipady=3)
        self.book_button = ttk.Button(actions, text="Забронировать выбранный стол", style="Accent.TButton",
                                      command=self.book)
        self.book_button.pack(side="left", ipadx=10, ipady=4)
        ttk.Label(card, text="Продолжительность брони — 2 часа.",
                  foreground="#718096").pack(anchor="w", pady=(7, 0))
        self.refresh_tables()

    @staticmethod
    def _entry(parent, label, row, column):
        cell = ttk.Frame(parent)
        cell.grid(row=row, column=column, sticky="ew", padx=7, pady=7)
        ttk.Label(cell, text=label).pack(anchor="w", pady=(0, 4))
        entry = ttk.Entry(cell)
        entry.pack(fill="x")
        return entry

    def refresh_tables(self):
        try:
            rows = [row for row in backend.get_restaurant_tables() if row["is_active"]]
            self.tables_tree.delete(*self.tables_tree.get_children())
            for row in rows:
                self.tables_tree.insert("", "end", iid=str(row["id"]), values=(
                    row["number"], row["capacity"], row.get("location") or "—",
                    "Да" if row.get("smoking_allowed") else "Нет",
                    "Да" if row.get("has_view") else "Нет",
                ))
            self.status.set(f"Выберите один из {len(rows)} столов. Проверим его доступность при бронировании.")
        except Exception as exc:
            self.tables_tree.delete(*self.tables_tree.get_children())
            self.status.set(f"Не удалось загрузить список столов: {exc}")

    def check_availability(self):
        try:
            selection = self.tables_tree.selection()
            if not selection:
                raise ValueError("Выберите стол из списка.")
            table_id = int(selection[0])
            starts_at = datetime.strptime(self.starts.get().strip(), DATE_FORMAT)
            ends_at = starts_at + timedelta(hours=2)
            guests_count = int(self.guests.get().strip())
            if guests_count < 1:
                raise ValueError("Количество гостей должно быть не меньше одного.")
            if starts_at <= datetime.now():
                raise ValueError("Выберите время в будущем.")
            with PostgreSQLDriver() as db:
                rows = db.fetch_all(
                    """SELECT t.id, t.number
                       FROM restaurant_tables AS t
                       WHERE t.id = %s AND t.is_active = TRUE AND t.capacity >= %s
                         AND NOT EXISTS (
                             SELECT 1 FROM bookings AS b
                             WHERE b.table_id = t.id AND b.status <> 'cancelled'
                               AND b.starts_at < %s AND b.ends_at > %s
                         )""",
                    (table_id, guests_count, ends_at, starts_at),
                )
            if rows:
                self.status.set(f"Стол {rows[0]['number']} свободен на выбранное время.")
                messagebox.showinfo("Стол свободен", self.status.get())
            else:
                self.status.set("Этот стол занят или его вместимости не хватит для вашей компании.")
                messagebox.showinfo("Стол недоступен", self.status.get())
        except Exception as exc:
            self.status.set("Не удалось проверить доступность. Проверьте данные и выбранный стол.")
            BookingApp.show_error(exc)

    def book(self):
        self.book_button.configure(state="disabled")
        self.status.set("Ищем свободный стол и оформляем бронирование…")
        self.update_idletasks()
        try:
            name, email = self.name.get().strip(), self.email.get().strip()
            selection = self.tables_tree.selection()
            if not selection:
                raise ValueError("Сначала выберите стол из списка.")
            selected_table_id = int(selection[0])
            starts_at = datetime.strptime(self.starts.get().strip(), DATE_FORMAT)
            ends_at = starts_at + timedelta(hours=2)
            guests_count = int(self.guests.get().strip())
            if not name or not email:
                raise ValueError("Укажите имя и электронную почту для подтверждения брони.")
            if guests_count < 1:
                raise ValueError("Количество гостей должно быть не меньше одного.")
            if starts_at <= datetime.now():
                raise ValueError("Выберите время в будущем.")

            with PostgreSQLDriver() as db:
                tables = db.fetch_all(
                    """SELECT t.id, t.number, t.capacity
                       FROM restaurant_tables AS t
                       WHERE t.id = %s AND t.is_active = TRUE AND t.capacity >= %s
                         AND NOT EXISTS (
                             SELECT 1 FROM bookings AS b
                             WHERE b.table_id = t.id AND b.status <> 'cancelled'
                               AND b.starts_at < %s AND b.ends_at > %s
                         )
                       ORDER BY t.capacity, t.number""",
                    (selected_table_id, guests_count, ends_at, starts_at),
                )
            if not tables:
                self.status.set("Выбранный стол не подходит или уже занят. Выберите другой стол или время.")
                messagebox.showinfo("Стол недоступен", self.status.get())
                return
            table = tables[0]
            users = backend.get_users()
            user = next((u for u in users if u["email"].casefold() == email.casefold()), None)
            if user is None:
                user = backend.create_user(User(name=name, email=email, phone=self.phone.get().strip() or None))
            else:
                backend.update_user(user["id"], {"name": name, "phone": self.phone.get().strip() or None})
            booking = backend.create_booking(Booking(
                user_id=user["id"], table_id=table["id"], starts_at=starts_at,
                ends_at=ends_at, guests_count=guests_count,
            ))
            self.status.set(f"Готово! Бронь №{booking['id']}, стол {table['number']}, "
                            f"{starts_at.strftime(DATE_FORMAT)}.")
            messagebox.showinfo("Стол забронирован",
                                f"Бронирование №{booking['id']}\nСтол {table['number']} · {guests_count} гостей\n"
                                f"{starts_at.strftime(DATE_FORMAT)}")
        except Exception as exc:
            self.status.set("Не удалось оформить бронь. Проверьте введённые данные и попробуйте ещё раз.")
            BookingApp.show_error(exc)
        finally:
            self.book_button.configure(state="normal")


class EntityTab(ttk.Frame):
    SPECS = {
        "users": {
            "title": "Клиенты", "list": backend.get_users, "get": backend.get_user,
            "create": lambda v: backend.create_user(User(**v)),
            "update": backend.update_user, "delete": backend.delete_user,
            "columns": [("id", "ID"), ("name", "Имя"), ("email", "Электронная почта"),
                        ("phone", "Телефон"), ("created_at", "Создан")],
            "fields": [("name", "Имя", "text"), ("email", "Электронная почта", "text"),
                       ("phone", "Телефон", "optional"), ("password_hash", "Хеш пароля", "optional")],
            "updates": [("name", "Имя", "text"), ("email", "Электронная почта", "text"),
                        ("phone", "Телефон", "optional"), ("password_hash", "Хеш пароля", "optional")],
        },
        "tables": {
            "title": "Столы", "list": backend.get_restaurant_tables, "get": backend.get_restaurant_table,
            "create": lambda v: backend.create_restaurant_table(Table(**v)),
            "update": backend.update_restaurant_table, "delete": backend.delete_restaurant_table,
            "columns": [("id", "ID"), ("number", "Номер"), ("capacity", "Вместимость"),
                        ("location", "Расположение"), ("is_active", "Активен"),
                        ("smoking_allowed", "Можно курить"), ("has_view", "Есть вид"), ("created_at", "Создан")],
            "fields": [("number", "Номер стола", "int"), ("capacity", "Вместимость", "int"),
                       ("location", "Расположение", "optional"), ("is_active", "Активен", "bool"),
                       ("smoking_allowed", "Можно курить", "bool"), ("has_view", "Есть вид", "bool")],
            "updates": [("number", "Номер стола", "int"), ("capacity", "Вместимость", "int"),
                        ("location", "Расположение", "optional"), ("is_active", "Активен", "bool"),
                        ("smoking_allowed", "Можно курить", "bool"), ("has_view", "Есть вид", "bool")],
        },
        "bookings": {
            "title": "Бронирования", "list": backend.get_bookings, "get": backend.get_booking,
            "create": lambda v: backend.create_booking(Booking(**v)),
            "update": backend.update_booking, "delete": backend.delete_booking,
            "columns": [("id", "ID"), ("user_id", "ID клиента"), ("table_id", "ID стола"),
                        ("starts_at", "Начало"), ("ends_at", "Окончание"),
                        ("guests_count", "Гостей"), ("status", "Статус")],
            "fields": [("user_id", "ID клиента", "int"), ("table_id", "ID стола", "int"),
                       ("starts_at", "Начало (ГГГГ-ММ-ДД ЧЧ:ММ)", "datetime"),
                       ("ends_at", "Окончание (ГГГГ-ММ-ДД ЧЧ:ММ)", "datetime"),
                       ("guests_count", "Количество гостей", "int")],
            "updates": [("user_id", "ID клиента", "int"), ("table_id", "ID стола", "int"),
                        ("starts_at", "Начало (ГГГГ-ММ-ДД ЧЧ:ММ)", "datetime"),
                        ("ends_at", "Окончание (ГГГГ-ММ-ДД ЧЧ:ММ)", "datetime"),
                        ("guests_count", "Количество гостей", "int"), ("status", "Статус", "status")],
        },
    }

    def __init__(self, parent, key):
        super().__init__(parent, padding=0)
        self.key = key
        self.spec = self.SPECS[key]
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg="#f4f6f8")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas, padding=14)
        body_id = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda _event: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(
            body_id, width=event.width))
        self._make_list()
        self._make_forms()

    def _make_list(self):
        top = ttk.Frame(self.body)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text=f"{self.spec['title']} в базе", font=("Segoe UI", 13, "bold")).pack(side="left")
        ttk.Button(top, text="Обновить список", command=self.refresh).pack(side="right")
        columns = [key for key, _ in self.spec["columns"]]
        grid = ttk.Frame(self.body)
        grid.pack(fill="both", expand=True)
        grid.rowconfigure(0, weight=1)
        grid.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(grid, columns=columns, show="headings", selectmode="browse")
        for key, title in self.spec["columns"]:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=120, minwidth=75, stretch=True)
        self.tree.column(columns[0], width=55, stretch=False)
        yscroll = ttk.Scrollbar(grid, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(grid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self._select_row)

    def _make_forms(self):
        forms = ttk.Frame(self.body)
        forms.pack(fill="x", pady=(13, 0))
        create_box = ttk.LabelFrame(forms, text="Добавить", padding=10)
        update_box = ttk.LabelFrame(forms, text="Найти, изменить или удалить", padding=10)
        create_box.pack(side="left", fill="both", expand=True, padx=(0, 8))
        update_box.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.create_vars = self._fields(create_box, self.spec["fields"])
        ttk.Button(create_box, text="Создать", style="Accent.TButton", command=self.create_record).grid(
            row=(len(self.create_vars)+1)//2, column=0, columnspan=2, sticky="w", pady=(9, 0))

        id_row = ttk.Frame(update_box)
        id_row.pack(fill="x", pady=(0, 6))
        ttk.Label(id_row, text="ID записи").pack(side="left")
        self.id_var = tk.StringVar()
        ttk.Entry(id_row, textvariable=self.id_var, width=10).pack(side="left", padx=7)
        ttk.Button(id_row, text="Найти", command=self.find_record).pack(side="left")
        ttk.Button(id_row, text="Удалить", command=self.delete_record).pack(side="right")
        update_fields = ttk.Frame(update_box)
        update_fields.pack(fill="x")
        self.update_vars = self._fields(update_fields, self.spec["updates"])
        ttk.Button(update_box, text="Сохранить изменения", command=self.update_record).pack(anchor="w", pady=(8, 0))

    @staticmethod
    def _fields(parent, fields):
        variables = {}
        for index, (name, label, kind) in enumerate(fields):
            row, col = divmod(index, 2)
            cell = ttk.Frame(parent)
            cell.grid(row=row, column=col, sticky="ew", padx=5, pady=3)
            parent.columnconfigure(col, weight=1)
            ttk.Label(cell, text=label).pack(anchor="w")
            var = tk.StringVar()
            if kind == "bool":
                widget = ttk.Combobox(cell, textvariable=var, values=("Да", "Нет"), state="readonly", width=18)
                widget.set("Да")
            elif kind == "status":
                widget = ttk.Combobox(cell, textvariable=var, values=STATUSES, state="readonly", width=18)
                widget.set("pending")
            else:
                widget = ttk.Entry(cell, textvariable=var, width=24, show="•" if name == "password_hash" else "")
            widget.pack(fill="x", pady=(2, 0))
            variables[name] = (var, kind)
        return variables

    def _values(self, variables, *, allow_blank=False):
        result = {}
        for name, (var, kind) in variables.items():
            value = var.get().strip()
            if kind == "optional" and not value:
                continue
            if not value and allow_blank:
                continue
            if not value:
                raise ValueError(f"Заполните поле «{name}».")
            if kind == "int":
                result[name] = int(value)
            elif kind == "datetime":
                result[name] = datetime.strptime(value, DATE_FORMAT)
            elif kind == "bool":
                result[name] = value == "Да"
            else:
                result[name] = value
        return result

    def refresh(self, silent=False):
        try:
            rows = self.spec["list"]()
            self.tree.delete(*self.tree.get_children())
            for record in rows:
                values = [self._display(record.get(key)) for key, _ in self.spec["columns"]]
                self.tree.insert("", "end", iid=str(record["id"]), values=values)
        except Exception as exc:
            if not silent:
                BookingApp.show_error(exc)

    @staticmethod
    def _display(value):
        if isinstance(value, datetime):
            return value.strftime(DATE_FORMAT)
        return "" if value is None else str(value)

    def create_record(self):
        try:
            record = self.spec["create"](self._values(self.create_vars))
            self.refresh()
            self.id_var.set(str(record.get("id", "")))
            messagebox.showinfo("Готово", f"Запись #{record.get('id')} создана.")
        except Exception as exc:
            BookingApp.show_error(exc)

    def find_record(self):
        try:
            record = self.spec["get"](int(self.id_var.get().strip()))
            if record is None:
                messagebox.showinfo("Поиск", "Запись с таким ID не найдена.")
                return
            for name, (var, kind) in self.update_vars.items():
                value = record.get(name)
                if kind == "bool":
                    var.set("Да" if value else "Нет")
                else:
                    var.set(self._display(value))
        except Exception as exc:
            BookingApp.show_error(exc)

    def update_record(self):
        try:
            selection = self.tree.selection()
            record_id = int(self.id_var.get().strip() or (selection[0] if selection else ""))
            data = self._values(self.update_vars, allow_blank=True)
            if not data:
                raise ValueError("Заполните хотя бы одно поле для изменения.")
            count = self.spec["update"](record_id, data)
            self.refresh()
            if count:
                self.id_var.set(str(record_id))
                self.find_record()
                messagebox.showinfo("Изменения сохранены", f"Запись #{record_id} обновлена.")
            else:
                messagebox.showwarning("Запись не изменена", f"Запись #{record_id} не найдена.")
        except Exception as exc:
            BookingApp.show_error(exc)

    def delete_record(self):
        try:
            record_id = int(self.id_var.get().strip())
            if not messagebox.askyesno("Подтверждение", f"Удалить запись #{record_id}?"):
                return
            count = self.spec["delete"](record_id)
            self.refresh()
            messagebox.showinfo("Готово", f"Удалено записей: {count}.")
        except Exception as exc:
            BookingApp.show_error(exc)

    def _select_row(self, _event):
        # Tk can deliver a queued selection event while the list is refreshing.
        # Ignore empty/stale selections instead of letting that callback break mainloop.
        try:
            if not self.tree.winfo_exists():
                return
            selected = self.tree.selection()
            if len(selected) != 1 or not self.tree.exists(selected[0]):
                return
            self.id_var.set(selected[0])
            self.find_record()
        except tk.TclError:
            return


if __name__ == "__main__":
    BookingApp().mainloop()
