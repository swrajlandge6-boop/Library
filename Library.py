"""
Library Management System in python
Tkinter (screens) + SQLite (database). Single file, no extra installs.
Run with:  python main.py
"""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

DB = "library.db"
CONDITIONS = ["Good", "Fair", "Damaged", "Lost"]
ISSUABLE = ("Good", "Fair")
BOOK_TYPES = [
    "Fiction",
    "Non-Fiction",
    "Autobiography",
    "Biography",
    "History",
    "Science",
    "Poetry",
    "Other",
]
FONT_FAMILY = "Segoe UI"
SORT_OPTIONS = {
    "Title (A-Z)": ("b.title COLLATE NOCASE ASC, b.serial_no ASC", False),
    "Title (Z-A)": ("b.title COLLATE NOCASE DESC, b.serial_no ASC", False),
    "Serial No. (Asc)": ("b.serial_no ASC", True),
    "Serial No. (Desc)": ("b.serial_no DESC", True),
}

THEMES = {
    "dark": {
        "bg": "#181a20", "panel": "#22252e", "tab_bar": "#1f222b", "field": "#2b2f3b",
        "row_alt": "#262a35", "fg": "#eef0f4", "muted": "#9aa0b4", "accent": "#4f8cff",
        "accent_hover": "#669cff", "accent_press": "#3b73e0", "btn_hover": "#313644",
        "select_bg": "#355ea8", "select_fg": "#ffffff", "border": "#363b4a",
        "heading": "#2c303d", "late": "#ff6b6b",
    },
    "light": {
        "bg": "#f4f5f7", "panel": "#ffffff", "tab_bar": "#e8ebf0", "field": "#ffffff",
        "row_alt": "#f9fafc", "fg": "#181a1f", "muted": "#5c6270", "accent": "#2563eb",
        "accent_hover": "#1d4ed8", "accent_press": "#1e40af", "btn_hover": "#dde2ea",
        "select_bg": "#dbeafe", "select_fg": "#1e3a8a", "border": "#d5d9e2",
        "heading": "#eef0f4", "late": "#dc2626",
    },
}


# =====================================================================
# PART 1: DATABASE
# =====================================================================
def db():
    return sqlite3.connect(DB)


def setup_database():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            serial_no TEXT PRIMARY KEY,
            title     TEXT NOT NULL,
            author    TEXT NOT NULL,
            book_type TEXT NOT NULL DEFAULT 'Other'
        );
        CREATE TABLE IF NOT EXISTS copies (
            copy_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            serial_no TEXT NOT NULL REFERENCES books(serial_no),
            condition TEXT NOT NULL DEFAULT 'Good',
            issued    INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS issues (
            issue_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            copy_id     INTEGER NOT NULL REFERENCES copies(copy_id),
            borrower    TEXT NOT NULL,
            issue_date  TEXT NOT NULL,
            days        INTEGER NOT NULL,
            due_date    TEXT NOT NULL,
            return_date TEXT
        );
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """)


def get_setting(key, default=None):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default


def set_setting(key, value):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))


def add_book(serial_no, title, author, book_type, copies, condition):
    with db() as c:
        if c.execute("SELECT 1 FROM books WHERE serial_no=?", (serial_no,)).fetchone():
            raise ValueError(f"Serial no. '{serial_no}' already exists.")
        c.execute("INSERT INTO books (serial_no, title, author, book_type) VALUES (?, ?, ?, ?)",
                  (serial_no, title, author, book_type))
        c.executemany("INSERT INTO copies (serial_no, condition) VALUES (?, ?)",
                      [(serial_no, condition)] * copies)


def delete_book(serial_no):
    with db() as c:
        if not c.execute("SELECT 1 FROM books WHERE serial_no=?", (serial_no,)).fetchone():
            raise ValueError(f"No book with serial no. '{serial_no}'.")
        issued_count = c.execute(
            "SELECT COUNT(*) FROM copies WHERE serial_no=? AND issued=1",
            (serial_no,)
        ).fetchone()[0]
        if issued_count > 0:
            raise ValueError(
                f"Cannot delete '{serial_no}' while {issued_count} copy/copies are currently issued."
            )
        c.execute(
            "DELETE FROM issues WHERE copy_id IN (SELECT copy_id FROM copies WHERE serial_no=?)",
            (serial_no,)
        )
        c.execute("DELETE FROM copies WHERE serial_no=?", (serial_no,))
        c.execute("DELETE FROM books WHERE serial_no=?", (serial_no,))


def search_books(text="", sort_by="Title (A-Z)"):
    like = f"%{text}%"
    order_sql, numeric_serial = SORT_OPTIONS.get(sort_by, SORT_OPTIONS["Title (A-Z)"])
    sql = f"""
        SELECT b.serial_no, b.title, b.author, b.book_type,
               COUNT(c.copy_id),
               COALESCE(SUM(c.issued), 0),
               COALESCE(SUM(CASE WHEN c.issued = 0 AND c.condition IN ('Good','Fair')
                                 THEN 1 ELSE 0 END), 0)
        FROM books b LEFT JOIN copies c ON c.serial_no = b.serial_no
        WHERE b.serial_no LIKE ? OR b.title LIKE ? OR b.author LIKE ? OR b.book_type LIKE ?
        GROUP BY b.serial_no ORDER BY {order_sql}"""
    with db() as c:
        rows = c.execute(sql, (like, like, like, like)).fetchall()
    if numeric_serial:
        descending = sort_by.endswith("(Desc)")
        rows = sorted(
            rows,
            key=lambda r: (
                0 if r[0].isdigit() else 1,
                int(r[0]) if r[0].isdigit() else r[0].lower(),
                r[0],
            ),
            reverse=descending,
        )
    return rows


def issue_book(serial_no, borrower, days):
    with db() as c:
        if not c.execute("SELECT 1 FROM books WHERE serial_no=?", (serial_no,)).fetchone():
            raise ValueError("No book with that serial no.")
        copy = c.execute(
            "SELECT copy_id FROM copies WHERE serial_no=? AND issued=0 "
            "AND condition IN ('Good','Fair') LIMIT 1", (serial_no,)).fetchone()
        if copy is None:
            raise ValueError("No copy of this book is available right now.")
        today = date.today()
        due = today + timedelta(days=days)
        c.execute("INSERT INTO issues (copy_id, borrower, issue_date, days, due_date) "
                  "VALUES (?, ?, ?, ?, ?)",
                  (copy[0], borrower, today.isoformat(), days, due.isoformat()))
        c.execute("UPDATE copies SET issued=1 WHERE copy_id=?", (copy[0],))
        return due.isoformat()


def active_issues():
    sql = """
        SELECT i.issue_id, c.copy_id, b.serial_no, b.title, i.borrower,
               i.issue_date, i.days, i.due_date
        FROM issues i
        JOIN copies c ON c.copy_id = i.copy_id
        JOIN books  b ON b.serial_no = c.serial_no
        WHERE i.return_date IS NULL ORDER BY i.due_date"""
    with db() as c:
        return c.execute(sql).fetchall()


def return_book(issue_id, condition):
    with db() as c:
        row = c.execute("SELECT copy_id FROM issues WHERE issue_id=? AND return_date IS NULL",
                        (issue_id,)).fetchone()
        if row is None:
            raise ValueError("This issue is already returned.")
        c.execute("UPDATE issues SET return_date=? WHERE issue_id=?",
                  (date.today().isoformat(), issue_id))
        c.execute("UPDATE copies SET issued=0, condition=? WHERE copy_id=?",
                  (condition, row[0]))


def list_copies():
    sql = """
        SELECT c.copy_id, b.serial_no, b.title, c.condition, c.issued
        FROM copies c JOIN books b ON b.serial_no = c.serial_no
        ORDER BY b.title, c.copy_id"""
    with db() as c:
        return c.execute(sql).fetchall()


def set_condition(copy_id, condition):
    with db() as c:
        c.execute("UPDATE copies SET condition=? WHERE copy_id=?", (condition, copy_id))


# =====================================================================
# PART 2: SCREENS
# =====================================================================
class SmoothPillTabs(tk.Canvas):
    """Three rounded pill tabs with a smoothly sliding active highlight."""

    def __init__(self, parent, labels, on_change, height=42, pad=4, radius=13):
        super().__init__(parent, height=height, highlightthickness=0, bd=0)
        self.labels, self.on_change = labels, on_change
        self.pill_h, self.pad, self.radius = height, pad, radius
        self.active_idx, self.hover_idx, self._anim_id = 0, None, None
        self._pill_x0, self._pill_x1 = float(pad), 160.0
        self._boxes, self._colors = [], {}

        self.bind("<Configure>", self._on_resize)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)

    def set_theme(self, colors):
        self._colors = colors
        self.configure(bg=colors["bg"])
        self._redraw(sync_pill=True)

    def select(self, idx, animate=True):
        if not (0 <= idx < len(self.labels)):
            return
        self.active_idx = idx
        if self.on_change:
            self.on_change(idx)
        if not self._boxes:
            return
        tx0, tx1 = self._boxes[idx]
        if animate:
            self._slide_to(tx0, tx1)
        else:
            self._pill_x0, self._pill_x1 = tx0, tx1
            self._redraw()

    def _hit_tab(self, x, y):
        if not (self.pad <= y <= self.pill_h - self.pad):
            return None
        for i, (x0, x1) in enumerate(self._boxes):
            if x0 <= x <= x1:
                return i
        return None

    def _on_resize(self, event):
        prev = list(self._boxes)
        count = len(self.labels)
        tab_w = max(event.width - self.pad * 2, count * 80) / count
        self._boxes = [(self.pad + i * tab_w + 2, self.pad + (i + 1) * tab_w - 2)
                       for i in range(count)]
        tx0, tx1 = self._boxes[self.active_idx]
        if not prev:
            self._pill_x0, self._pill_x1 = tx0, tx1
        else:
            px0, px1 = prev[self.active_idx]
            span = max(px1 - px0, 1.0)
            new_span = tx1 - tx0
            self._pill_x0 = tx0 + ((self._pill_x0 - px0) / span) * new_span
            self._pill_x1 = tx0 + ((self._pill_x1 - px0) / span) * new_span
        self._redraw()

    def _on_motion(self, event):
        hit = self._hit_tab(event.x, event.y)
        self.configure(cursor="hand2" if hit is not None else "")
        if hit != self.hover_idx:
            self.hover_idx = hit
            self._redraw()

    def _on_leave(self, _event):
        if self.hover_idx is not None:
            self.hover_idx = None
            self.configure(cursor="")
            self._redraw()

    def _on_click(self, event):
        hit = self._hit_tab(event.x, event.y)
        if hit is not None:
            self.select(hit, animate=True)

    def _slide_to(self, tx0, tx1):
        if self._anim_id is not None:
            self.after_cancel(self._anim_id)

        def step():
            dx0, dx1 = tx0 - self._pill_x0, tx1 - self._pill_x1
            if abs(dx0) < 0.75 and abs(dx1) < 0.75:
                self._pill_x0, self._pill_x1, self._anim_id = tx0, tx1, None
                self._redraw()
                return
            self._pill_x0 += dx0 * 0.34
            self._pill_x1 += dx1 * 0.34
            self._redraw()
            self._anim_id = self.after(12, step)

        step()

    def _round_rect(self, x0, y0, x1, y1, r):
        r = min(r, abs(x1 - x0) / 2.0, abs(y1 - y0) / 2.0)
        return [
            x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
            x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
        ]

    def _redraw(self, sync_pill=False):
        if not self._colors or not self._boxes:
            return
        if sync_pill:
            self._pill_x0, self._pill_x1 = self._boxes[self.active_idx]
        t = self._colors
        w, h = max(self.winfo_width(), 1), self.pill_h
        y0, y1 = float(self.pad), float(h - self.pad)
        self.delete("all")
        self.create_polygon(self._round_rect(0, 0, w, h, self.radius + 3),
                            smooth=True, fill=t["tab_bar"], outline=t["border"], width=1)
        if self.hover_idx is not None and self.hover_idx != self.active_idx:
            hx0, hx1 = self._boxes[self.hover_idx]
            self.create_polygon(self._round_rect(hx0, y0, hx1, y1, self.radius),
                                smooth=True, fill=t["btn_hover"], outline="")
        self.create_polygon(self._round_rect(self._pill_x0, y0, self._pill_x1, y1, self.radius),
                            smooth=True, fill=t["accent"], outline="")
        for i, label in enumerate(self.labels):
            x0, x1 = self._boxes[i]
            selected = (i == self.active_idx)
            fg = "#ffffff" if selected else (t["fg"] if i == self.hover_idx else t["muted"])
            self.create_text((x0 + x1) / 2.0, h / 2.0, text=label,
                             fill=fg, font=(FONT_FAMILY, 10, "bold"))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("1040x640")
        self.minsize(840, 520)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=14, pady=(12, 6))
        ttk.Label(top, text="Library Management System", style="Title.TLabel").pack(side="left")
        self.theme_btn = ttk.Button(top, command=self.toggle_theme, cursor="hand2")
        self.theme_btn.pack(side="right")

        self.section_tabs = SmoothPillTabs(
            self, ["Books", "Issue / Return", "Copies & Condition"],
            on_change=self._show_section)
        self.section_tabs.pack(fill="x", padx=14, pady=(0, 8))

        host = ttk.Frame(self)
        host.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self._sections = [ttk.Frame(host, padding=4) for _ in range(3)]
        self.books_tab, self.issue_tab, self.copies_tab = self._sections

        self.build_books_tab()
        self.build_issue_tab()
        self.build_copies_tab()

        saved = get_setting("theme", "dark")
        self.apply_theme(saved if saved in THEMES else "dark")
        self.section_tabs.select(0, animate=False)
        self.refresh_all()

    def _show_section(self, idx):
        for i, frame in enumerate(self._sections):
            frame.pack(fill="both", expand=True) if i == idx else frame.pack_forget()

    def toggle_theme(self):
        new = "light" if self.theme_name == "dark" else "dark"
        self.apply_theme(new)
        set_setting("theme", new)

    def apply_theme(self, name):
        t = THEMES[name]
        self.theme_name = name
        self.theme_btn.configure(text="Light Mode" if name == "dark" else "Dark Mode")

        style = ttk.Style(self)
        style.theme_use("clam")
        self.configure(bg=t["bg"])

        f_base = (FONT_FAMILY, 10)
        f_bold = (FONT_FAMILY, 10, "bold")

        style.configure(".", background=t["bg"], foreground=t["fg"], fieldbackground=t["field"],
                        bordercolor=t["border"], lightcolor=t["border"], darkcolor=t["border"],
                        troughcolor=t["panel"], focuscolor=t["accent"], font=f_base)
        style.configure("TFrame", background=t["bg"])
        style.configure("TLabel", background=t["bg"], foreground=t["fg"], font=f_base)
        style.configure("Title.TLabel", font=(FONT_FAMILY, 14, "bold"))
        style.configure("TLabelframe", background=t["panel"], bordercolor=t["border"],
                        relief="solid", borderwidth=1, padding=(12, 8))
        style.configure("TLabelframe.Label", background=t["panel"], foreground=t["fg"],
                        font=f_bold, padding=(4, 0))

        style.configure("TButton", background=t["panel"], foreground=t["fg"],
                        bordercolor=t["border"], lightcolor=t["panel"], darkcolor=t["panel"],
                        font=f_bold, padding=(14, 7), borderwidth=1, relief="flat")
        style.map("TButton",
                  background=[("active", t["btn_hover"]), ("pressed", t["border"])],
                  bordercolor=[("focus", t["accent"]), ("active", t["accent"])])

        style.configure("Accent.TButton", background=t["accent"], foreground="#ffffff",
                        bordercolor=t["accent"], lightcolor=t["accent"], darkcolor=t["accent"],
                        font=f_bold, padding=(16, 7), borderwidth=0, relief="flat")
        style.map("Accent.TButton",
                  background=[("active", t["accent_hover"]), ("pressed", t["accent_press"])],
                  foreground=[("active", "#ffffff"), ("pressed", "#ffffff")])

        for kind in ("TEntry", "TSpinbox", "TCombobox"):
            style.configure(kind, fieldbackground=t["field"], foreground=t["fg"],
                            insertcolor=t["fg"], arrowcolor=t["fg"], background=t["field"],
                            bordercolor=t["border"], padding=(8, 5))
            style.map(kind, bordercolor=[("focus", t["accent"])])

        style.map("TCombobox",
                  fieldbackground=[("readonly", t["field"])],
                  foreground=[("readonly", t["fg"])],
                  selectbackground=[("readonly", t["field"])],
                  selectforeground=[("readonly", t["fg"])])

        style.configure("Treeview", background=t["field"], fieldbackground=t["field"],
                        foreground=t["fg"], rowheight=28, bordercolor=t["border"], font=f_base)
        style.map("Treeview", background=[("selected", t["select_bg"])],
                  foreground=[("selected", t["select_fg"])])
        style.configure("Treeview.Heading", background=t["heading"], foreground=t["fg"],
                        font=f_bold, padding=(8, 7), relief="flat")
        style.map("Treeview.Heading", background=[("active", t["btn_hover"])])

        style.configure("Vertical.TScrollbar", background=t["border"], troughcolor=t["bg"],
                        arrowcolor=t["fg"], bordercolor=t["bg"],
                        lightcolor=t["border"], darkcolor=t["border"])
        style.map("Vertical.TScrollbar",
                  background=[("active", t["accent"]), ("!active", t["border"])],
                  lightcolor=[("active", t["accent"]), ("!active", t["border"])],
                  darkcolor=[("active", t["accent"]), ("!active", t["border"])])

        self.section_tabs.set_theme(t)
        for tbl in (self.books_table, self.issues_table, self.copies_table):
            tbl.tag_configure("odd", background=t["row_alt"])
            tbl.tag_configure("even", background=t["field"])
        self.issues_table.tag_configure("late", foreground=t["late"], font=f_bold)

        self.option_add("*TCombobox*Listbox.background", t["field"])
        self.option_add("*TCombobox*Listbox.foreground", t["fg"])
        self.option_add("*TCombobox*Listbox.selectBackground", t["select_bg"])
        self.option_add("*TCombobox*Listbox.selectForeground", t["select_fg"])
        self.option_add("*TCombobox*Listbox.font", f_base)
        for box in self.find_comboboxes(self):
            try:
                pop = self.tk.call("ttk::combobox::PopdownWindow", str(box))
                self.tk.call(f"{pop}.f.l", "configure", "-background", t["field"],
                             "-foreground", t["fg"], "-selectbackground", t["select_bg"],
                             "-selectforeground", t["select_fg"], "-font", f_base)
            except tk.TclError:
                pass

    def find_comboboxes(self, widget):
        found = [widget] if isinstance(widget, ttk.Combobox) else []
        for child in widget.winfo_children():
            found.extend(self.find_comboboxes(child))
        return found

    def _grid_field(self, parent, text, widget, row, col):
        ttk.Label(parent, text=text).grid(row=row, column=col * 2, padx=(6, 8), pady=6, sticky="e")
        widget.grid(row=row, column=col * 2 + 1, padx=(0, 14), pady=6, sticky="w")

    def _cta_button(self, parent, text, command):
        return ttk.Button(parent, text=text, style="Accent.TButton", cursor="hand2", command=command)

    def _parse_positive_int(self, raw, label):
        try:
            val = int(raw)
            if val < 1:
                raise ValueError
            return val
        except ValueError:
            messagebox.showwarning("Invalid number", f"{label} must be a whole number, 1 or more.")
            return None

    def _selected_first_col(self, table, prompt):
        sel = table.selection()
        if not sel:
            messagebox.showwarning("Select a row", prompt)
            return None
        return table.item(sel[0], "values")[0]

    def make_table(self, parent, columns, widths):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=4, pady=8)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        for col, w in zip(columns, widths):
            table.heading(col, text=col)
            table.column(col, width=w, anchor="w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return table

    def fill_table(self, table, rows, extra_tags=None):
        table.delete(*table.get_children())
        for i, row in enumerate(rows):
            tags = ["odd" if i % 2 else "even"]
            if extra_tags and extra_tags[i]:
                tags.append(extra_tags[i])
            table.insert("", "end", values=row, tags=tuple(tags))

    # ---------- TAB 1: BOOKS ----------
    def build_books_tab(self):
        form = ttk.LabelFrame(self.books_tab, text="Add a New Book")
        form.pack(fill="x", padx=4, pady=(4, 8))

        self.v_serial, self.v_title = tk.StringVar(), tk.StringVar()
        self.v_author, self.v_type = tk.StringVar(), tk.StringVar(value=BOOK_TYPES[0])
        self.v_copies, self.v_cond = tk.StringVar(value="1"), tk.StringVar(value="Good")

        self._grid_field(form, "Serial No.", ttk.Entry(form, textvariable=self.v_serial, width=28), 0, 0)
        self._grid_field(form, "Title", ttk.Entry(form, textvariable=self.v_title, width=28), 0, 1)
        self._grid_field(form, "Author", ttk.Entry(form, textvariable=self.v_author, width=28), 1, 0)
        self._grid_field(form, "Type",
                         ttk.Combobox(form, textvariable=self.v_type, values=BOOK_TYPES,
                                      state="readonly", width=25), 1, 1)
        self._grid_field(form, "No. of Copies", ttk.Entry(form, textvariable=self.v_copies, width=28), 2, 0)
        self._grid_field(form, "Condition",
                         ttk.Combobox(form, textvariable=self.v_cond, values=CONDITIONS,
                                      state="readonly", width=25), 2, 1)
        self._cta_button(form, "Add Book", self.on_add_book).grid(row=3, column=3, padx=6, pady=6, sticky="e")

        search = ttk.Frame(self.books_tab)
        search.pack(fill="x", padx=4, pady=(2, 0))
        ttk.Label(search, text="Search (title / author / type / serial):").pack(side="left")
        self.v_search = tk.StringVar()
        self.v_search.trace_add("write", lambda *_: self.refresh_books())
        ttk.Entry(search, textvariable=self.v_search, width=32).pack(side="left", padx=8)

        ttk.Label(search, text="Sort by:").pack(side="left", padx=(8, 4))
        self.v_sort = tk.StringVar(value="Title (A-Z)")
        sort_box = ttk.Combobox(search, textvariable=self.v_sort,
                                values=list(SORT_OPTIONS.keys()), state="readonly", width=18)
        sort_box.pack(side="left")
        sort_box.bind("<<ComboboxSelected>>", lambda *_: self.refresh_books())

        self.books_table = self.make_table(
            self.books_tab,
            ("Serial No", "Title", "Author", "Type", "Total Copies", "Issued", "Available"),
            (95, 260, 190, 130, 95, 75, 85))

        action_bar = ttk.Frame(self.books_tab)
        action_bar.pack(fill="x", padx=4, pady=(0, 4))
        ttk.Button(action_bar, text="Delete Selected Book", cursor="hand2",
                   command=self.on_delete_book).pack(side="right")

    def on_add_book(self):
        serial = self.v_serial.get().strip()
        title = self.v_title.get().strip()
        author = self.v_author.get().strip()
        book_type = self.v_type.get().strip() or "Other"
        if not (serial and title and author):
            messagebox.showwarning("Missing details", "Please fill serial no., title and author.")
            return
        copies = self._parse_positive_int(self.v_copies.get(), "No. of copies")
        if copies is None:
            return
        try:
            add_book(serial, title, author, book_type, copies, self.v_cond.get())
        except ValueError as e:
            messagebox.showerror("Cannot add book", str(e))
            return
        for var in (self.v_serial, self.v_title, self.v_author):
            var.set("")
        self.v_type.set(BOOK_TYPES[0])
        self.v_copies.set("1")
        self.v_cond.set("Good")
        self.refresh_all()
        messagebox.showinfo("Done", f"'{title}' ({book_type}) added with {copies} copy/copies.")

    def on_delete_book(self):
        sel = self.books_table.selection()
        if not sel:
            messagebox.showwarning("Select a book", "Click a book in the table first.")
            return
        serial_no, title = self.books_table.item(sel[0], "values")[:2]
        confirm = messagebox.askyesno(
            "Confirm delete",
            f"Delete '{title}' (Serial No. {serial_no}) and all its copy/issue history?"
        )
        if not confirm:
            return
        try:
            delete_book(serial_no)
        except ValueError as e:
            messagebox.showerror("Cannot delete book", str(e))
            return
        self.refresh_all()
        messagebox.showinfo("Deleted", f"'{title}' has been deleted.")

    def refresh_books(self):
        self.fill_table(
            self.books_table,
            search_books(self.v_search.get().strip(), self.v_sort.get())
        )

    # ---------- TAB 2: ISSUE / RETURN ----------
    def build_issue_tab(self):
        issue = ttk.LabelFrame(self.issue_tab, text="Issue a Book")
        issue.pack(fill="x", padx=4, pady=(4, 8))
        self.v_i_serial, self.v_i_name = tk.StringVar(), tk.StringVar()
        self.v_i_days = tk.StringVar(value="14")

        self._grid_field(issue, "Book Serial No.", ttk.Entry(issue, textvariable=self.v_i_serial, width=18), 0, 0)
        self._grid_field(issue, "Issued To", ttk.Entry(issue, textvariable=self.v_i_name, width=22), 0, 1)
        self._grid_field(issue, "Days", ttk.Spinbox(issue, from_=1, to=90, textvariable=self.v_i_days, width=6), 0, 2)
        self._cta_button(issue, "Issue Book", self.on_issue).grid(row=0, column=6, padx=6, pady=6)

        ttk.Label(self.issue_tab, text="Books currently issued (highlighted rows are overdue):").pack(anchor="w", padx=6)
        self.issues_table = self.make_table(
            self.issue_tab,
            ("Issue ID", "Copy ID", "Serial No", "Title", "Issued To", "Issue Date", "Days", "Due Date", "Status"),
            (80, 80, 85, 220, 140, 100, 60, 100, 115))

        ret = ttk.LabelFrame(self.issue_tab, text="Return Selected Book")
        ret.pack(fill="x", padx=4, pady=(4, 4))
        self.v_r_cond = tk.StringVar(value="Good")
        ttk.Label(ret, text="Condition on return:").pack(side="left", padx=(6, 8), pady=4)
        ttk.Combobox(ret, textvariable=self.v_r_cond, values=CONDITIONS, state="readonly",
                     width=14).pack(side="left", padx=(0, 12), pady=4)
        self._cta_button(ret, "Return Book", self.on_return).pack(side="left", padx=4, pady=4)

    def on_issue(self):
        serial, name = self.v_i_serial.get().strip(), self.v_i_name.get().strip()
        if not (serial and name):
            messagebox.showwarning("Missing details", "Please enter the serial no. and the borrower's name.")
            return
        days = self._parse_positive_int(self.v_i_days.get(), "Days")
        if days is None:
            return
        try:
            due = issue_book(serial, name, days)
        except ValueError as e:
            messagebox.showerror("Cannot issue", str(e))
            return
        self.v_i_serial.set("")
        self.v_i_name.set("")
        self.refresh_all()
        messagebox.showinfo("Issued", f"Book issued to {name}. Due date: {due}")

    def on_return(self):
        issue_id = self._selected_first_col(self.issues_table, "Click a row in the table first.")
        if issue_id is None:
            return
        try:
            return_book(int(issue_id), self.v_r_cond.get())
        except ValueError as e:
            messagebox.showerror("Cannot return", str(e))
            return
        self.refresh_all()
        messagebox.showinfo("Returned", "Book returned and condition updated.")

    def refresh_issues(self):
        rows, tags, today = [], [], date.today()
        for r in active_issues():
            late_days = (today - date.fromisoformat(r[7])).days
            rows.append(r + (f"OVERDUE {late_days}d" if late_days > 0 else "On time",))
            tags.append("late" if late_days > 0 else "")
        self.fill_table(self.issues_table, rows, tags)

    # ---------- TAB 3: COPIES & CONDITION ----------
    def build_copies_tab(self):
        self.copies_table = self.make_table(
            self.copies_tab, ("Copy ID", "Serial No", "Title", "Condition", "Status"),
            (80, 110, 340, 110, 110))
        bar = ttk.LabelFrame(self.copies_tab, text="Update Selected Copy Condition")
        bar.pack(fill="x", padx=4, pady=(4, 4))
        self.v_c_cond = tk.StringVar(value="Good")
        ttk.Combobox(bar, textvariable=self.v_c_cond, values=CONDITIONS, state="readonly",
                     width=14).pack(side="left", padx=(6, 12), pady=4)
        self._cta_button(bar, "Update Condition", self.on_set_condition).pack(side="left", padx=4, pady=4)

    def on_set_condition(self):
        copy_id = self._selected_first_col(self.copies_table, "Click a copy in the table first.")
        if copy_id is None:
            return
        set_condition(int(copy_id), self.v_c_cond.get())
        self.refresh_all()

    def refresh_copies(self):
        rows = [(cid, s, t, cond, "Issued" if iss else "On shelf")
                for cid, s, t, cond, iss in list_copies()]
        self.fill_table(self.copies_table, rows)

    def refresh_all(self):
        self.refresh_books()
        self.refresh_issues()
        self.refresh_copies()


if __name__ == "__main__":
    setup_database()
    App().mainloop()
