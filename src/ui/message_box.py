"""One reusable inline message, built on tk.Message. Replaces pop-up modals.

    box = MessageBox(parent)
    box.pack(fill="x")
    box.tell("Saved.")                              # green note
    box.tell("Username is taken.", ok=False)        # red error
    box.ask("Delete Maria?", on_yes=do_delete, yes_text="Delete", danger=True)   # question + Yes/No

While a question is showing, `on_busy(True)` is called so the owner can hide its own buttons;
`on_busy(False)` when the question is answered.
"""
from __future__ import annotations

from tkinter import Frame, Message
from typing import Callable

from config import COLORS, SIZE, font
from ui.hover_button import HoverButton


class MessageBox(Frame):
    def __init__(self, parent, width: int = 320, on_busy: Callable[[bool], None] | None = None):
        super().__init__(parent, bg=COLORS["white"])
        self._on_busy = on_busy
        self._text = Message(self, text="", width=width, anchor="w", justify="left",
                             bg=COLORS["white"], font=font(SIZE["smaller"]))
        self._text.pack(fill="x")
        self._buttons = Frame(self, bg=COLORS["white"])
        self._asking = False

    @property
    def asking(self) -> bool:
        return self._asking

    def tell(self, text: str, ok: bool = True) -> None:
        """Show a note (green) or an error (red). An empty text clears the box."""
        self._close_question()
        self._text.config(text=text, fg=COLORS["highlight"] if ok else COLORS["danger"])

    def ask(self, text: str, on_yes: Callable[[], None], yes_text: str = "Yes", no_text: str = "No",
            danger: bool = False) -> None:
        """Show a question with two buttons. `on_yes` runs only if the user confirms."""
        self._close_question()
        self._asking = True
        self._text.config(text=text, fg=COLORS["darkNavy"])
        yes_style = (dict(bg=COLORS["danger"], hover_bg="#B91C1C") if danger
                     else dict(bg=COLORS["primary"], hover_bg=COLORS["secondary"]))
        HoverButton(self._buttons, yes_text, lambda: self._answer(on_yes), **yes_style).pack(
            side="left", fill="x", expand=True)
        HoverButton(self._buttons, no_text, lambda: self._answer(None), bg=COLORS["white"],
                    hover_bg=COLORS["borderGray"], fg=COLORS["darkNavy"]).pack(
            side="left", fill="x", expand=True, padx=(10, 0))
        self._buttons.pack(fill="x", pady=(10, 0))
        if self._on_busy:
            self._on_busy(True)

    def _answer(self, on_yes: Callable[[], None] | None) -> None:
        self._close_question()
        self._text.config(text="")
        if on_yes:
            on_yes()

    def _close_question(self) -> None:
        if not self._asking:
            return
        self._asking = False
        for child in self._buttons.winfo_children():
            child.destroy()
        self._buttons.pack_forget()
        if self._on_busy:
            self._on_busy(False)
