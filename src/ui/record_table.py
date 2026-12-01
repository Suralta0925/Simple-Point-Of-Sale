"""A selectable table: click a row to select it, click empty space (or press Esc) to un-select."""
from __future__ import annotations

from tkinter import Frame, Label, ttk
from typing import Callable, Sequence

from config import COLORS, SIZE, font

# (key, heading, width in px, alignment)
Column = tuple[str, str, int, str]


class RecordTable(Frame):
    """Rows are (row_id, values). `on_select(row_id)` is called when the USER changes the selection;
    it receives None when nothing is selected any more."""

    def __init__(self, parent, columns: Sequence[Column], on_select: Callable[[str | None], None],
                 empty_text: str = "Nothing here yet."):
        super().__init__(parent, bg=COLORS["white"])
        self._on_select = on_select
        self._selected: str | None = None
        self._empty_text = empty_text

        self.tree = ttk.Treeview(
            self, style="Quick.Treeview", columns=[c[0] for c in columns], show="headings", selectmode="browse",
        )
        for key, heading, width, anchor in columns:
            self.tree.heading(key, text=heading, anchor=anchor)
            self.tree.column(key, width=width, minwidth=60, anchor=anchor, stretch=True)
        self.tree.tag_configure("odd", background=COLORS["lightGray"])

        bar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self._empty = Label(self.tree, text=empty_text, bg=COLORS["white"], fg=COLORS["muted"],
                            font=font(SIZE["smaller"]))

        self.tree.bind("<<TreeviewSelect>>", self._changed)
        self.tree.bind("<Button-1>", self._clicked, add="+")
        self.tree.bind("<Escape>", lambda _e: self.clear_selection())

    # ------------------------------------------------------------------ data
    @property
    def selected_id(self) -> str | None:
        return self._selected

    def set_rows(self, rows: Sequence[tuple[str, Sequence]], empty_text: str | None = None) -> None:
        """Replace all rows. The selected row stays selected if it is still in the new list."""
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

    def clear_selection(self) -> None:
        """Un-select without telling `on_select` (the caller already knows)."""
        self._selected = None
        self.tree.selection_remove(*self.tree.selection())

    def show_row(self, row_id: str) -> None:
        """Scroll so the row is visible (without selecting it)."""
        if self.tree.exists(row_id):
            self.tree.see(row_id)

    # --------------------------------------------------------------- events
    def _changed(self, _event=None) -> None:
        chosen = self.tree.selection()
        new = chosen[0] if chosen else None
        # Tk delivers this event a moment AFTER a change, also for changes we made ourselves
        # (set_rows, clear_selection). Only react when it differs from what we already know.
        if new == self._selected:
            return
        self._selected = new
        self._on_select(new)

    def _clicked(self, event) -> None:
        if self.tree.identify_region(event.x, event.y) == "nothing":  # empty space below the rows
            self.tree.selection_remove(*self.tree.selection())
