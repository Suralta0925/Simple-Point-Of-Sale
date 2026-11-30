from tkinter import Label

from .base import Page


class ProductsPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        Label(self, text="Products View", bg=self["bg"]).pack()
