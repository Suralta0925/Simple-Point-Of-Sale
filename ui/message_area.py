"""The message area: plain tkinter (tk.Message + tk.Button), shown inside the page, no pop-up windows.

    message = MessageArea(parent)
    message.pack(fill="x")

    message.show("Saved.")                         # a message with an OK button
    message.show("Wrong password.", error=True)    # same, in red
    message.ask("Delete Maria?", on_yes=delete)    # a question with Yes / No buttons

It is empty (takes no space) until one of those is called. `on_busy(True/False)` tells the owner when
a message appears / goes away, so it can hide its own buttons meanwhile.
"""
from tkinter import Button, Frame, Message

from config import COLORS, SIZE, font


class MessageArea(Frame):
    def __init__(self, parent, width=320, on_busy=None, bg=COLORS["white"]):
        super().__init__(parent, bg=bg)
        self._bg, self._on_busy, self._open = bg, on_busy, False
        self._text = Message(self, text="", width=width, anchor="w", justify="left", bg=bg,
                             fg=COLORS["darkNavy"], font=font(SIZE["smaller"]))
        self._buttons = Frame(self, bg=bg)

    @property
    def is_open(self):
        return self._open

    def show(self, text, error=False, on_ok=None):
        """A message with one OK button. `on_ok` (optional) runs when it is clicked."""
        self._open_with(text, COLORS["danger"] if error else COLORS["darkNavy"])
        self._button("OK", lambda: self._finish(on_ok))

    def ask(self, text, on_yes, yes="Yes", no="No"):
        """A question with two buttons. `on_yes` only runs if the user clicks the first one."""
        self._open_with(text, COLORS["darkNavy"])
        self._button(yes, lambda: self._finish(on_yes))
        self._button(no, lambda: self._finish(None))

    def hide(self):
        if self._open:
            self._finish(None)

    # ------------------------------------------------------------------ inside
    def _open_with(self, text, color):
        self._clear()
        self._text.config(text=text, fg=color)
        self._text.pack(fill="x")
        self._buttons.pack(fill="x", pady=(8, 0))
        if not self._open:
            self._open = True
            if self._on_busy:
                self._on_busy(True)

    def _button(self, text, command):
        Button(self._buttons, text=text, command=command, font=font(SIZE["smaller"]), width=8,
               relief="solid", bd=1, bg=COLORS["white"], fg=COLORS["darkNavy"], cursor="hand2",
               ).pack(side="left", padx=(0, 8))

    def _clear(self):
        for button in self._buttons.winfo_children():
            button.destroy()

    def _finish(self, then):
        self._clear()
        self._text.pack_forget()
        self._buttons.pack_forget()
        self._open = False
        if self._on_busy:
            self._on_busy(False)
        if then:
            then()
