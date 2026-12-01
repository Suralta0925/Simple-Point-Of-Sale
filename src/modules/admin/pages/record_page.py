"""Shared layout for the Users and Products pages:

    [ search box ............................ ] [ New ]
    +-------------------------------+  +------------------+
    |  table (click a row)          |  |  details form    |
    +-------------------------------+  +------------------+

Click a row -> its details appear in the form (Edit / Delete). Nothing selected -> the form is empty
and adds a new record. A subclass only says WHAT the records are (columns, fields, service calls).
"""
from __future__ import annotations

from tkinter import Frame, Label, messagebox
from typing import Any, Sequence

from config import COLORS
from service import ServiceResponse
from ui import Field, HoverButton, PlaceholderEntry, RecordForm, RecordTable

from .base import Page

SEARCH_ICON_SHRINK = 15
FORM_WIDTH = 400


class RecordPage(Page):
    # ---- a subclass fills these in ----
    NOUN = "record"                 # "user" -> "Add user", "New user"
    SEARCH_HINT = "Search"
    COLUMNS: Sequence[tuple] = ()   # (key, heading, width, anchor)
    FIELDS: Sequence[Field] = ()
    EDIT_LABELS: dict[str, str] = {}
    HIDDEN_IN_VIEW: Sequence[str] = ()

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._records: dict[int, Any] = {}
        self._build_header(app.images)

        body = Frame(self, bg=COLORS["lightGray"], padx=30)
        body.pack(fill="both", expand=True, pady=(0, 30))

        card = Frame(body, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(side="left", fill="both", expand=True)
        self.table = RecordTable(card, self.COLUMNS, self._row_selected, empty_text=f"No {self.NOUN}s yet.")
        self.table.pack(fill="both", expand=True)

        side = Frame(body, bg=COLORS["white"], bd=1, relief="solid", width=FORM_WIDTH)
        side.pack(side="right", fill="y", padx=(20, 0))
        side.pack_propagate(False)
        self.form = RecordForm(
            side, self.NOUN, self.FIELDS,
            on_add=self._add, on_save=self._save, on_delete=self._delete,
            confirm_label=self.record_name, edit_labels=self.EDIT_LABELS, hidden_in_view=self.HIDDEN_IN_VIEW,
        )
        self.form.pack(fill="both", expand=True)

    # ---------------------------------------------------------------- subclass hooks
    def load_records(self) -> ServiceResponse:
        """-> ServiceResponse whose data is a list of records."""
        raise NotImplementedError

    def record_id(self, record) -> int: raise NotImplementedError
    def table_values(self, record) -> Sequence: raise NotImplementedError
    def form_values(self, record) -> dict: raise NotImplementedError
    def search_text(self, record) -> str: raise NotImplementedError
    def record_name(self, values: dict) -> str: return "this record"

    def create(self, values: dict) -> ServiceResponse: raise NotImplementedError
    def update(self, record_id: int, values: dict) -> ServiceResponse: raise NotImplementedError
    def remove(self, record_id: int) -> ServiceResponse: raise NotImplementedError

    # ---------------------------------------------------------------- header
    def _build_header(self, images) -> None:
        header = Frame(self, bg=COLORS["lightGray"], padx=30, pady=30)
        header.pack(fill="x")

        bar = Frame(header, bg="white", padx=10, pady=10)
        bar.pack(fill="x", expand=True, side="left", padx=(0, 20))
        Label(bar, image=images.get("search", SEARCH_ICON_SHRINK), bg="white").pack(side="left", padx=(0, 20))
        self.search_box = PlaceholderEntry(
            bar, placeholder=self.SEARCH_HINT,
            bg="white", fg="black", relief="flat", bd=0, highlightthickness=0,
        )
        self.search_box.pack(side="left", fill="x", expand=True)
        self.search_box.bind("<KeyRelease>", lambda _e: self._show_rows())

        HoverButton(
            header, text=f"New {self.NOUN}", bg="white", hover_bg=COLORS["primary"], fg="black",
            command=self._new,
        ).pack(side="right")

    # ---------------------------------------------------------------- data
    def on_show(self) -> None:
        """Reload every time the page is opened, so the list is never stale."""
        self._reload()

    def _reload(self) -> None:
        result = self.load_records()
        if not result.success:
            messagebox.showerror(self.NOUN.capitalize(), result.message)
            return
        self._records = {self.record_id(r): r for r in result.data}
        self._show_rows()
        # the record in the form may have been deleted by someone else
        if self.form.record_id is not None and self.form.record_id not in self._records:
            self.form.show_empty()

    def _show_rows(self) -> None:
        term = self.search_box.get().strip().lower()
        rows = [(str(rid), self.table_values(r)) for rid, r in self._records.items()
                if term in self.search_text(r).lower()]
        self.table.set_rows(rows, empty_text="No matches." if term else f"No {self.NOUN}s yet.")

    # ---------------------------------------------------------------- events
    def _new(self) -> None:
        self.table.clear_selection()
        self.form.show_empty()
        self.form.focus_first()

    def _row_selected(self, row_id: str | None) -> None:
        if row_id is None:
            self.form.show_empty()
        else:
            record = self._records[int(row_id)]
            self.form.show_record(int(row_id), self.form_values(record))

    def _add(self, values: dict) -> str | None:
        result = self.create(values)
        if not result.success:
            return result.message
        self._reload()
        self.table.show_row(str(result.data))
        self.form.show_empty(note=f"{result.message} Add another, or click a row to edit it.")
        return None

    def _save(self, record_id: int, values: dict) -> str | None:
        result = self.update(record_id, values)
        if not result.success:
            return result.message
        self._reload()
        record = self._records.get(record_id)
        if record is not None:
            self.form.show_record(record_id, self.form_values(record))
        self.form.note(result.message)
        return None

    def _delete(self, record_id: int) -> str | None:
        result = self.remove(record_id)
        if not result.success:
            return result.message
        self.table.clear_selection()
        self._reload()
        self.form.show_empty(note=result.message)
        return None
