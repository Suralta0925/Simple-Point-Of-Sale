from tkinter import Button
from typing import Callable

from config import COLORS, font, SIZE


class HoverButton(Button):
    """Flat button that changes colour while the mouse is over it."""

    def __init__(self, parent, text: str, command: Callable[[], None] = None,
                 bg: str = COLORS["primary"], hover_bg: str = COLORS["secondary"], fg: str = COLORS["white"]):
        super().__init__(
            parent, text=text, command=command, font=font(SIZE["smaller"]),
            bg=bg, fg=fg, activebackground=hover_bg, activeforeground=fg,
            relief="flat", bd=0, padx=20, pady=10, cursor="hand2",
        )
        self.bind("<Enter>", lambda _e: self.config(bg=hover_bg, fg='white', activeforeground='white'))
        self.bind("<Leave>", lambda _e: self.config(bg=bg, fg=fg, activeforeground=fg))