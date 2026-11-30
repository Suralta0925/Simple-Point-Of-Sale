from tkinter import Label

from .base import Page


class SalesPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        Label(self, text="Sales View", bg=self["bg"]).pack()
