from tkinter import Label

from core import BaseScreen


class CashierView(BaseScreen):
    def __init__(self, master, app):
        super().__init__(master, app)
        Label(self, text="Cashier Page").pack()
