from datetime import datetime
from tkinter import Frame, Label, Text

import sample_data as data  # DB: replace with your own module (see sample_data.py)
from config import COLORS, SIZE, font
from ui.helpers import peso, receipt_text
from ui.message_area import MessageArea
from ui.table import Table
from ui.widgets import HoverButton, LabeledEntry, plain_button

PANEL_WIDTH = 440


class SalesPage(Frame):
    """Sales history. Pick a sale and its receipt appears on the right straight away (no refunds)."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"], padx=30, pady=30)
        self.app = app
        self._sales = {}

        Label(self, text="Sales history", bg=COLORS["lightGray"], fg=COLORS["darkNavy"],
              font=font(SIZE["text2"], bold=True)).pack(anchor="w")
        Label(self, text="Filter by date, then click a sale to see its receipt.", bg=COLORS["lightGray"],
              fg=COLORS["muted"], font=font(SIZE["smaller"])).pack(anchor="w", pady=(0, 15))

        bar = Frame(self, bg=COLORS["white"], bd=1, relief="solid", padx=15, pady=8)
        bar.pack(fill="x")
        self._from = LabeledEntry(bar, "From (YYYY-MM-DD)", gap_below=0)
        self._to = LabeledEntry(bar, "To (YYYY-MM-DD)", gap_below=0)
        self._from.pack(side="left", padx=(0, 15))
        self._to.pack(side="left", padx=(0, 15))
        buttons = Frame(bar, bg=COLORS["white"])
        buttons.pack(side="left", anchor="s", pady=(0, 2))
        HoverButton(buttons, "Filter", self._load).pack(side="left", padx=(0, 10))
        plain_button(buttons, "Show all", self._show_all).pack(side="left")
        self._message = MessageArea(bar, width=360)
        self._message.pack(side="left", padx=20)

        self._summary = Label(self, bg=COLORS["lightGray"], fg=COLORS["highlight"], font=font(SIZE["smaller"], bold=True))
        self._summary.pack(anchor="w", pady=10)

        body = Frame(self, bg=COLORS["lightGray"])
        body.pack(fill="both", expand=True)
        card = Frame(body, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(side="left", fill="both", expand=True)
        self._table = Table(card, (("id", "Sale", 70, "w"), ("when", "Date & time", 170, "w"),
                                   ("cashier", "Cashier", 150, "w"), ("total", "Total", 110, "e")),
                            on_select=self._show_receipt, empty_text="No sales found.")
        self._table.pack(fill="both", expand=True)

        side = Frame(body, bg=COLORS["white"], bd=1, relief="solid", width=PANEL_WIDTH)
        side.pack(side="right", fill="y", padx=(20, 0))
        side.pack_propagate(False)
        Label(side, text="Receipt", bg=COLORS["white"], fg=COLORS["darkNavy"],
              font=font(SIZE["text"], bold=True)).pack(anchor="w", padx=25, pady=(25, 10))
        self._receipt = Text(side, width=38, font=("Courier", 11), relief="flat", bg=COLORS["lightGray"],
                             fg=COLORS["darkNavy"], padx=14, pady=14, state="disabled", cursor="arrow")
        self._receipt.pack(fill="both", expand=True, padx=25, pady=(0, 25))
        self._clear_receipt()

    def on_show(self):
        self._load()

    def _show_all(self):
        self._from.clear()
        self._to.clear()
        self._load()

    def _dates(self):
        """The two filter boxes as dates (or None when empty). ValueError if one is not a date."""
        try:
            return tuple(datetime.strptime(box.get().strip(), "%Y-%m-%d").date() if box.get().strip() else None
                         for box in (self._from, self._to))
        except ValueError:
            raise ValueError("Dates must look like 2026-11-26.") from None

    def _load(self):
        self._message.hide()
        try:
            date_from, date_to = self._dates()
        except ValueError as error:
            self._message.show(str(error), error=True)
            return
        # DB needs: sales (newest first), optionally only those between date_from and date_to (inclusive):
        #   sale_id, sale_date, cashier (users.first_name + last_name via JOIN), total_amount,
        #   amount_received and change_amount (from payments)
        sales = data.get_sales(date_from, date_to)
        self._sales = {s["sale_id"]: s for s in sales}
        self._table.set_rows([(str(s["sale_id"]), (f"#{s['sale_id']}", f"{s['sale_date']:%Y-%m-%d %H:%M}",
                                                    s["cashier"], peso(s["total_amount"]))) for s in sales])
        total = sum(s["total_amount"] for s in sales)
        average = total / len(sales) if sales else 0
        self._summary.config(text=f"Sales {peso(total)}   ·   Transactions {len(sales)}   ·   "
                                  f"Average sale {peso(average)}")
        if self._table.selected_id is None:
            self._clear_receipt()

    def _show_receipt(self, row_id):
        if row_id is None:
            self._clear_receipt()
            return
        sale = self._sales[int(row_id)]
        # DB needs: the lines of this sale: product_name (JOIN products), quantity, unit_price
        #   (sale_items.unit_price = the price when it was sold, not today's price)
        self._set_receipt(receipt_text(sale, data.get_sale_items(sale["sale_id"])))

    def _clear_receipt(self):
        self._set_receipt("\n\n   Click a sale on the left\n   to see its receipt.")

    def _set_receipt(self, text):
        self._receipt.config(state="normal")
        self._receipt.delete("1.0", "end")
        self._receipt.insert("1.0", text)
        self._receipt.config(state="disabled")
