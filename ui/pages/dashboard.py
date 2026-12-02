from tkinter import Frame, Label

import sample_data as data  # DB: replace with your own module (see sample_data.py)
from config import COLORS, SIZE, font
from ui.helpers import peso
from ui.table import Table


class DashboardPage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"], padx=30, pady=30)
        self.app = app

        self._cards = Frame(self, bg=COLORS["lightGray"])
        self._cards.pack(fill="x")
        self._value = {}
        for column, (key, title) in enumerate((("sales_total", "Total sales"), ("sales_count", "Transactions"),
                                               ("product_count", "Products"), ("user_count", "Users"))):
            card = Frame(self._cards, bg=COLORS["white"], bd=1, relief="solid", padx=20, pady=16)
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 15, 0))
            self._cards.columnconfigure(column, weight=1, uniform="cards")
            Label(card, text=title, bg=COLORS["white"], fg=COLORS["muted"], font=font(SIZE["smaller"])).pack(anchor="w")
            self._value[key] = Label(card, bg=COLORS["white"], fg=COLORS["darkNavy"], font=font(SIZE["text2"], bold=True))
            self._value[key].pack(anchor="w")

        grid = Frame(self, bg=COLORS["lightGray"])
        grid.pack(fill="both", expand=True, pady=(25, 0))
        grid.columnconfigure((0, 1, 2), weight=1, uniform="tables")
        grid.rowconfigure(0, weight=1)
        self._recent = self._section(grid, 0, "Recent sales", "The latest transactions",
                                     (("id", "Sale", 60, "w"), ("when", "Date & time", 130, "w"),
                                      ("cashier", "Cashier", 100, "w"), ("total", "Total", 90, "e")))
        self._top = self._section(grid, 1, "Top products", "Best sellers by quantity sold",
                                  (("name", "Product", 150, "w"), ("qty", "Sold", 60, "e"), ("amount", "Sales", 100, "e")))
        self._low = self._section(grid, 2, "Low stock", "10 units or fewer left",
                                  (("name", "Product", 180, "w"), ("stock", "Stock", 70, "e")))

    def _section(self, parent, column, title, subtitle, columns):
        box = Frame(parent, bg=COLORS["lightGray"])
        box.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 15, 0))
        Label(box, text=title, bg=COLORS["lightGray"], fg=COLORS["darkNavy"], font=font(SIZE["text"], bold=True)).pack(anchor="w")
        Label(box, text=subtitle, bg=COLORS["lightGray"], fg=COLORS["muted"], font=font(SIZE["smaller"])).pack(anchor="w", pady=(0, 8))
        card = Frame(box, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(fill="both", expand=True)
        table = Table(card, columns, empty_text="Nothing to show.")
        table.pack(fill="both", expand=True)
        return table

    def on_show(self):
        # DB needs (one dict, see sample_data.get_dashboard for the exact keys):
        #   sales_total    SUM(sales.total_amount)            sales_count   COUNT(*) of sales
        #   product_count  COUNT of ACTIVE products           user_count    COUNT of ACTIVE users
        #   recent_sales   the 5 newest sales: sale_id, sale_date, cashier (first + last name), total_amount
        #   top_products   up to 5 best sellers: product_name, quantity_sold (SUM sale_items.quantity),
        #                  amount (SUM quantity * unit_price), biggest quantity first
        #   low_stock      ACTIVE products with stock_quantity <= 10: product_name, stock_quantity, lowest first
        stats = data.get_dashboard()
        self._value["sales_total"].config(text=peso(stats["sales_total"]))
        for key in ("sales_count", "product_count", "user_count"):
            self._value[key].config(text=str(stats[key]))
        self._recent.set_rows([(str(s["sale_id"]), (f"#{s['sale_id']}", f"{s['sale_date']:%b %d, %H:%M}",
                                                     s["cashier"], peso(s["total_amount"])))
                               for s in stats["recent_sales"]])
        self._top.set_rows([(str(i), (r["product_name"], r["quantity_sold"], peso(r["amount"])))
                            for i, r in enumerate(stats["top_products"])])
        self._low.set_rows([(str(i), (r["product_name"], r["stock_quantity"]))
                            for i, r in enumerate(stats["low_stock"])])
