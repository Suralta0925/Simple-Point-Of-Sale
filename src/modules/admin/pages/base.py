from tkinter import Frame

from config import COLORS


class Page(Frame):
    """Parent class of everything shown in the admin content area."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"])
        self.app = app

    def on_show(self) -> None:
        """Called every time the page is brought to the front. Override to refresh data."""
