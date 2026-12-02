"""Shared layout of the Users and Products pages:

    [ search ............................ ] [ New ]
    +-------------------------------+  +------------------+
    |  table (click a row)          |  |  details form    |
    +-------------------------------+  +------------------+

Click a row -> its details appear in the form, with Edit / Delete.
Nothing selected -> the form is empty and adds a new record.
A subclass only says WHAT the records are: columns, fields, and where the data comes from.
"""
from tkinter import Frame

from config import COLORS
from ui.record_form import RecordForm
from ui.table import Table
from ui.widgets import HoverButton, SearchBar

FORM_WIDTH = 400


class RecordPage(Frame):
    # ---- a subclass fills these in ----
    NOUN = "record"          # "user" -> "Add user", "New user"
    SEARCH_HINT = "Search"
    COLUMNS = ()             # (key, heading, width, "w"/"e")
    FIELDS = ()              # list of Field
    EDIT_LABELS = {}         # field name -> label while editing
    HIDDEN_IN_VIEW = ()      # field names not shown while just viewing

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"])
        self.app = app
        self._records = {}   # record id -> record (a dict)

        header = Frame(self, bg=COLORS["lightGray"], padx=30, pady=30)
        header.pack(fill="x")
        self.search = SearchBar(header, self.SEARCH_HINT, self._show_rows)
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 20))
        HoverButton(header, f"New {self.NOUN}", self._new, bg=COLORS["white"], fg=COLORS["darkNavy"],
                    hover_bg=COLORS["primary"]).pack(side="right")

        body = Frame(self, bg=COLORS["lightGray"], padx=30)
        body.pack(fill="both", expand=True, pady=(0, 30))
        card = Frame(body, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(side="left", fill="both", expand=True)
        self.table = Table(card, self.COLUMNS, on_select=self._row_selected, empty_text=f"No {self.NOUN}s yet.")
        self.table.pack(fill="both", expand=True)

        side = Frame(body, bg=COLORS["white"], bd=1, relief="solid", width=FORM_WIDTH)
        side.pack(side="right", fill="y", padx=(20, 0))
        side.pack_propagate(False)
        self.form = RecordForm(side, self.NOUN, self.FIELDS, self._add, self._save, self._delete,
                               record_name=self.record_name, edit_labels=self.EDIT_LABELS,
                               hidden_in_view=self.HIDDEN_IN_VIEW)
        self.form.pack(fill="both", expand=True)

    # ---------------------------------------------------------------- the subclass provides
    def load(self):                   return []        # -> list of records (dicts)
    def record_id(self, record):      raise NotImplementedError
    def table_values(self, record):   raise NotImplementedError   # tuple, one value per column
    def form_values(self, record):    raise NotImplementedError   # {field name: value}
    def search_text(self, record):    raise NotImplementedError   # text the search box looks in
    def record_name(self, values):    return "this record"        # used in "Delete ...?"
    def create(self, values):         raise NotImplementedError   # -> new id, or raise ValueError
    def update(self, record_id, values): raise NotImplementedError
    def remove(self, record_id):      raise NotImplementedError

    # ---------------------------------------------------------------- data
    def on_show(self):
        """Called every time the page is opened, so the list is never stale."""
        self._reload()

    def _reload(self):
        self._records = {self.record_id(r): r for r in self.load()}
        self._show_rows()
        if self.form.record_id is not None and self.form.record_id not in self._records:
            self.form.show_empty()

    def _show_rows(self):
        term = self.search.get().lower()
        rows = [(str(rid), self.table_values(r)) for rid, r in self._records.items()
                if term in self.search_text(r).lower()]
        self.table.set_rows(rows, empty_text="No matches." if term else f"No {self.NOUN}s yet.")

    # ---------------------------------------------------------------- events
    def _new(self):
        self.table.clear_selection()
        self.form.show_empty()
        self.form.focus_first()

    def _row_selected(self, row_id):
        if row_id is None:
            self.form.show_empty()
        else:
            self.form.show_record(int(row_id), self.form_values(self._records[int(row_id)]))

    def _add(self, values):
        new_id = self.create(values)
        self._reload()
        self.table.show_row(str(new_id))

    def _save(self, record_id, values):
        self.update(record_id, values)
        self._reload()
        self.form.show_record(record_id, self.form_values(self._records[record_id]))

    def _delete(self, record_id):
        self.remove(record_id)
        self.table.clear_selection()
        self._reload()
        self.form.show_empty()
