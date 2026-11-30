"""Small reusable widgets. Each one is a normal Tk widget with our styling built in."""
from __future__ import annotations
import ui.modal
from tkinter import END, Button, Entry, Frame, Label, Toplevel
from typing import Callable, Sequence, Self

from ui import modal
from ui.hover_button import HoverButton
from config import COLORS, SIZE, font


class Logo(Frame):
    """QUICK (navy) + MART (blue) wordmark."""

    def __init__(self, parent, size: int, bg: str = COLORS["white"]):
        super().__init__(parent, bg=bg)
        for text, color in (("QUICK", COLORS["darkNavy"]), ("MART", COLORS["primary"])):
            Label(self, text=text, font=font(size, bold=True), bg=bg, fg=color).pack(side="left", anchor="nw")




from tkinter import Toplevel, Frame, Label, Button




class LabeledEntry(Frame):
    """A bold label above a bordered text box (the border turns blue while typing)."""

    def __init__(self, parent, label: str, show: str | None = None, gap_below: int = 10):
        super().__init__(parent, bg=COLORS["white"])
        Label(
            self, text=label, font=font(SIZE["smaller"], bold=True),
            bg=COLORS["white"], fg=COLORS["darkerGray"],
        ).pack(anchor="w")

        box = Frame(
            self, bg=COLORS["white"], highlightthickness=2,
            highlightbackground=COLORS["borderGray"],  # ring when not focused
            highlightcolor=COLORS["primary"],          # ring when focused
        )
        box.pack(fill="x", pady=(10, gap_below))

        self._entry = Entry(
            box, font=font(SIZE["smaller"]), bg=COLORS["white"], fg=COLORS["darkerGray"],
            relief="flat", bd=0, highlightthickness=0, show=show,
        )
        self._entry.pack(fill="both", padx=10, pady=10)

    def get(self) -> str:
        return self._entry.get()

    def clear(self) -> None:
        self._entry.delete(0, END)

    def focus_entry(self) -> None:
        self._entry.focus_set()

    def on_enter(self, callback: Callable[[], None]) -> None:
        self._entry.bind("<Return>", lambda _e: callback())


class PlaceholderEntry(Entry):
    """Entry that shows grey hint text until you click into it."""

    def __init__(self, parent, placeholder: str, placeholder_color: str = "grey", **kwargs):
        super().__init__(parent, **kwargs)
        self._placeholder = placeholder
        self._placeholder_color = placeholder_color
        self._normal_color = self.cget("fg")
        self._showing_placeholder = False

        self.bind("<FocusIn>", self._hide_placeholder)
        self.bind("<FocusOut>", self._show_placeholder)
        self._show_placeholder()

    def get(self) -> str:
        return "" if self._showing_placeholder else super().get()

    def _hide_placeholder(self, _event=None) -> None:
        if self._showing_placeholder:
            self.delete(0, END)
            self.config(fg=self._normal_color)
            self._showing_placeholder = False

    def _show_placeholder(self, _event=None) -> None:
        if not super().get():
            self.insert(0, self._placeholder)
            self.config(fg=self._placeholder_color)
            self._showing_placeholder = True



class DataTable(Frame):
    """A simple grid table: grey header row, then one row per record."""

    def __init__(self, parent, app, columns: Sequence[str]):
        super().__init__(parent, bg=COLORS["white"])
        self._cells: list[Label] = []
        self.app = app
        for col, title in enumerate(columns):
            self.columnconfigure(col, weight=1, uniform="col")
            Label(
                self, text=title.upper(), bg=COLORS["lightGray"], fg="black", padx=10, pady=10,
            ).grid(row=0, column=col, sticky="ew")

    def set_rows(self, rows: Sequence[Sequence]) -> None:
        """Replace the body of the table. Each row is a sequence matching `columns`."""
        for cell in self._cells:
            cell.destroy()
        self._cells.clear()

        for row_number, row in enumerate(rows, start=1):
            top_gap = 20 if row_number == 1 else 0  # breathing room under the header
            for col, value in enumerate(row):
                cell = Label(self, text=str(value), bg=COLORS["white"], fg="black")
                cell.grid(row=row_number, column=col, pady=(top_gap, 0))
                self._cells.append(cell)

            actionFrame = Frame(self, bg='white')
            actionFrame.grid(row=row_number, column=len(row), pady=(top_gap, 0))
            editbtn = HoverButton(
                actionFrame,
                text='edit',
                command= lambda user_id = row[0] : self._onEdit(user_id),
                fg=COLORS['primary'],
                bg='white',
                hover_bg=COLORS['primary']
            )
            editbtn.pack(side='left')
            deletebtn = HoverButton(
                actionFrame,
                text="delete",
                fg='red',
                bg='white',
                hover_bg='red',
                command=lambda user_id = row[0] : self._onDelete(user_id)
            )
            deletebtn.pack()


    def _onEdit(self, user_id):
        pass

    def _onDelete(self, user_id):

        if user_id == self.app.session.user.user_id:
            modal.message(self, "You cannot delete your own record!")
        else:
            modal.delete(self, "Delete", command=)