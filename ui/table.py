"""Tables: the ttk look (apply_styles) and Table, a list you can click."""
from tkinter import Frame, Label, ttk

from config import COLORS, SIZE, font


def apply_styles(root):
    """Call once, right after creating the window."""
    style = ttk.Style(root)
    style.theme_use("clam")  # the only built-in theme that honours our colours on every OS

    style.configure("Quick.Treeview", background=COLORS["white"], fieldbackground=COLORS["white"],
                    foreground=COLORS["darkNavy"], rowheight=36, borderwidth=0, font=font(SIZE["smaller"]))
    style.map("Quick.Treeview", background=[("selected", COLORS["selected"])],
              foreground=[("selected", COLORS["darkNavy"])])
    style.configure("Quick.Treeview.Heading", background=COLORS["lightGray"], foreground=COLORS["muted"],
                    relief="flat", padding=(10, 10), font=font(SIZE["smaller"], bold=True))
    style.map("Quick.Treeview.Heading", background=[("active", COLORS["lightGray"])])
    style.layout("Quick.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no outer border

    style.configure("Quick.TCombobox", fieldbackground=COLORS["white"], background=COLORS["white"],
                    foreground=COLORS["darkNavy"], arrowcolor=COLORS["muted"], borderwidth=0, padding=8,
                    selectbackground=COLORS["white"], selectforeground=COLORS["darkNavy"])
    style.map("Quick.TCombobox",
              fieldbackground=[("disabled", COLORS["lightGray"]), ("readonly", COLORS["white"])],
              foreground=[("disabled", COLORS["darkNavy"])],
              arrowcolor=[("disabled", COLORS["lightGray"])],
              background=[("disabled", COLORS["lightGray"])])
    root.option_add("*TCombobox*Listbox.font", font(SIZE["smaller"]))
    root.option_add("*TCombobox*Listbox.selectBackground", COLORS["primary"])


class Table(Frame):
    """A scrollable list.
        columns   [(key, heading, width, "w" or "e"), ...]
        on_select called with the row id when the user clicks a row, and with None when nothing is selected
        on_double called with the row id on a double click (optional)
    Fill it with set_rows([(row_id, (value, value, ...)), ...]). Row ids are strings."""

    def __init__(self, parent, columns, on_select=None, on_double=None, empty_text="Nothing here yet.",
                 height=10):
        super().__init__(parent, bg=COLORS["white"])
        self._on_select, self._selected, self._empty_text = on_select, None, empty_text

        self.tree = ttk.Treeview(self, style="Quick.Treeview", columns=[c[0] for c in columns],
                                 show="headings", selectmode="browse", height=height)
        for key, heading, width, anchor in columns:
            self.tree.heading(key, text=heading, anchor=anchor)
            self.tree.column(key, width=width, minwidth=50, anchor=anchor, stretch=True)
        self.tree.tag_configure("odd", background=COLORS["lightGray"])
        bar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self._empty = Label(self.tree, bg=COLORS["white"], fg=COLORS["muted"], font=font(SIZE["smaller"]))

        self.tree.bind("<<TreeviewSelect>>", self._changed)
        self.tree.bind("<Button-1>", self._clicked, add="+")
        self.tree.bind("<Escape>", lambda _e: self.clear_selection())
        if on_double:
            self.tree.bind("<Double-1>", lambda _e: self._selected and on_double(self._selected))

    @property
    def selected_id(self):
        return self._selected

    def set_rows(self, rows, empty_text=None):
        """Replace all rows. The selected row stays selected if it is still there."""
        keep = self._selected
        self.tree.delete(*self.tree.get_children())
        ids = []
        for position, (row_id, values) in enumerate(rows):
            self.tree.insert("", "end", iid=row_id, values=list(values), tags=("odd",) if position % 2 else ())
            ids.append(row_id)
        if keep in ids:
            self.tree.selection_set(keep)
        else:
            self._selected = None
        if empty_text is not None:
            self._empty_text = empty_text
        if ids:
            self._empty.place_forget()
        else:
            self._empty.config(text=self._empty_text)
            self._empty.place(relx=0.5, rely=0.4, anchor="center")

    def select(self, row_id):
        """Select a row from code (does not call on_select)."""
        if self.tree.exists(row_id):
            self._selected = row_id
            self.tree.selection_set(row_id)

    def clear_selection(self):
        """Un-select from code (does not call on_select)."""
        self._selected = None
        self.tree.selection_remove(*self.tree.selection())

    def show_row(self, row_id):
        """Scroll so the row is visible, without selecting it."""
        if self.tree.exists(row_id):
            self.tree.see(row_id)

    def _changed(self, _event=None):
        chosen = self.tree.selection()
        new = chosen[0] if chosen else None
        # Tk sends this event a moment AFTER any change, also the ones made from code.
        # Only react when it differs from what we already know.
        if new == self._selected:
            return
        self._selected = new
        if self._on_select:
            self._on_select(new)

    def _clicked(self, event):
        if self.tree.identify_region(event.x, event.y) == "nothing":  # click on empty space = un-select
            self.tree.selection_remove(*self.tree.selection())
