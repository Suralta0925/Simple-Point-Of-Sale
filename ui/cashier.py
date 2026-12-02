from tkinter import Frame, Label, Text

import sample_data as data  # DB: replace with your own module (see sample_data.py)
from config import COLORS, SIZE, font
from ui.helpers import parse_money, peso, receipt_text
from ui.message_area import MessageArea
from ui.table import Table
from ui.widgets import HoverButton, LabeledEntry, Logo, SearchBar, danger_button, plain_button

PANEL_WIDTH = 470


class CashierScreen(Frame):
    """The register. Left: products (double-click or [Add to sale]). Right: the current sale.
    After [Complete sale] the receipt takes the place of the sale, right there."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"])
        self.app = app
        self.cart = {}        # product_id -> {"product_id", "name", "price", "stock", "qty"}
        self._products = {}   # product_id -> product dict

        bar = Frame(self, bg=COLORS["white"], padx=30, pady=15)
        bar.pack(fill="x")
        Logo(bar, SIZE["text2"]).pack(side="left")
        Label(bar, text="CASHIER", bg=COLORS["white"], fg=COLORS["muted"],
              font=font(SIZE["smaller"], bold=True)).pack(side="left", padx=15, pady=(8, 0))
        danger_button(bar, "Sign out", app.sign_out).pack(side="right")
        Label(bar, text=f"{app.user['first_name']} {app.user['last_name']}", bg=COLORS["white"],
              fg=COLORS["darkNavy"], font=font(SIZE["smaller"], bold=True)).pack(side="right", padx=20)

        body = Frame(self, bg=COLORS["lightGray"], padx=30, pady=25)
        body.pack(fill="both", expand=True)
        self._build_products(body)
        side = Frame(body, bg=COLORS["white"], bd=1, relief="solid", width=PANEL_WIDTH)
        side.pack(side="right", fill="y", padx=(20, 0))
        side.pack_propagate(False)
        self._build_sale(side)
        self._build_receipt(side)
        self._show_sale()
        self._load_products()

    # ------------------------------------------------------------------ left: products
    def _build_products(self, body):
        left = Frame(body, bg=COLORS["lightGray"])
        left.pack(side="left", fill="both", expand=True)
        self._search = SearchBar(left, "Search products", self._show_products)
        self._search.pack(fill="x", pady=(0, 15))
        card = Frame(left, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(fill="both", expand=True)
        self._product_table = Table(card, (("name", "Product", 260, "w"), ("category", "Category", 140, "w"),
                                           ("price", "Price", 100, "e"), ("stock", "Stock", 70, "e")),
                                    on_double=self._add_selected, empty_text="No products found.")
        self._product_table.pack(fill="both", expand=True)
        HoverButton(left, "Add to sale", lambda: self._add_selected(self._product_table.selected_id)).pack(
            anchor="w", pady=(15, 0))

    def _load_products(self):
        # DB needs: every ACTIVE product: product_id, product_name, category_name (JOIN categories),
        #   selling_price, stock_quantity   (same as the Products page)
        self._products = {p["product_id"]: p for p in data.get_products()}
        self._show_products()

    def _show_products(self):
        term = self._search.get().lower()
        rows = [(str(pid), (p["product_name"], p["category_name"], peso(p["selling_price"]), p["stock_quantity"]))
                for pid, p in self._products.items() if term in f"{p['product_name']} {p['category_name']}".lower()]
        self._product_table.set_rows(rows, empty_text="No matches." if term else "No products yet.")

    # ------------------------------------------------------------------ right: current sale
    def _build_sale(self, side):
        self._sale = Frame(side, bg=COLORS["white"], padx=25, pady=25)
        Label(self._sale, text="Current sale", bg=COLORS["white"], fg=COLORS["darkNavy"],
              font=font(SIZE["text"], bold=True)).pack(anchor="w", pady=(0, 10))
        card = Frame(self._sale, bg=COLORS["white"], bd=1, relief="solid")
        card.pack(fill="both", expand=True)
        self._lines = Table(card, (("name", "Product", 170, "w"), ("qty", "Qty", 40, "e"),
                                   ("price", "Price", 80, "e"), ("amount", "Amount", 90, "e")),
                            empty_text="Nothing added yet.", height=6)
        self._lines.pack(fill="both", expand=True)

        tools = Frame(self._sale, bg=COLORS["white"])
        tools.pack(fill="x", pady=10)
        HoverButton(tools, "+", lambda: self._change_qty(1), padx=14).pack(side="left", padx=(0, 6))
        HoverButton(tools, "−", lambda: self._change_qty(-1), padx=14).pack(side="left", padx=(0, 6))
        plain_button(tools, "Remove", lambda: self._change_qty(-999)).pack(side="left")

        self._total = Label(self._sale, bg=COLORS["white"], fg=COLORS["darkNavy"], font=font(SIZE["text2"], bold=True))
        self._total.pack(anchor="w")
        self._cash = LabeledEntry(self._sale, "Amount received (₱)")
        self._cash.pack(fill="x", pady=(10, 0))
        self._cash.on_change(self._update_totals)
        self._change = Label(self._sale, bg=COLORS["white"], fg=COLORS["highlight"], font=font(SIZE["text"], bold=True))
        self._change.pack(anchor="w", pady=(0, 10))

        self._sale_message = MessageArea(self._sale, width=400)
        self._sale_message.pack(fill="x", pady=(0, 10))
        buttons = Frame(self._sale, bg=COLORS["white"])
        buttons.pack(fill="x")
        HoverButton(buttons, "Complete sale", self._complete).pack(side="left", fill="x", expand=True)
        plain_button(buttons, "Clear sale", self._clear_sale).pack(side="left", padx=(10, 0))

    def _add_selected(self, product_id):
        if product_id is None:
            self._sale_message.show("Click a product first.", error=True)
            return
        product = self._products[int(product_id)]
        line = self.cart.setdefault(product["product_id"], dict(
            product_id=product["product_id"], name=product["product_name"], price=product["selling_price"],
            stock=product["stock_quantity"], qty=0))
        if line["qty"] >= line["stock"]:
            if line["qty"] == 0:
                del self.cart[product["product_id"]]
            self._sale_message.show(f"Only {line['stock']} of {line['name']} in stock.", error=True)
            return
        line["qty"] += 1
        self._refresh_cart(select=product["product_id"])

    def _change_qty(self, delta):
        chosen = self._lines.selected_id
        if chosen is None:
            return
        line = self.cart[int(chosen)]
        line["qty"] = min(line["qty"] + delta, line["stock"]) if delta != -999 else 0
        if line["qty"] <= 0:
            del self.cart[line["product_id"]]
            self._refresh_cart()
        else:
            self._refresh_cart(select=line["product_id"])

    def _refresh_cart(self, select=None):
        self._lines.set_rows([(str(pid), (l["name"], l["qty"], peso(l["price"]), peso(l["price"] * l["qty"])))
                              for pid, l in self.cart.items()])
        if select is not None:
            self._lines.select(str(select))
        self._update_totals()

    def _total_amount(self):
        return sum((l["price"] * l["qty"] for l in self.cart.values()), 0)

    def _update_totals(self):
        total = self._total_amount()
        self._total.config(text=f"Total {peso(total)}")
        try:
            received = parse_money(self._cash.get()) if self._cash.get().strip() else 0
        except ValueError:
            received = 0
        self._change.config(text=f"Change {peso(max(0, received - total))}")

    def _clear_sale(self):
        if not self.cart:
            return
        self._sale_message.ask("Clear the whole sale?", on_yes=self._reset_sale, yes="Clear", no="Keep")

    def _reset_sale(self):
        self.cart.clear()
        self._cash.clear()
        self._refresh_cart()

    def _complete(self):
        if self._sale_message.is_open:
            return
        try:
            if not self.cart:
                raise ValueError("Add at least one product.")
            received = parse_money(self._cash.get() or "0", "Amount received")
            if received < self._total_amount():
                raise ValueError("The amount received is less than the total.")
            # DB needs ONE TRANSACTION (see sample_data.save_sale): insert the sale, its lines and the
            #   payment, and subtract the quantities from the products' stock. Returns the new sale_id.
            lines = [dict(product_id=l["product_id"], quantity=l["qty"], unit_price=l["price"])
                     for l in self.cart.values()]
            sale_id = data.save_sale(self.app.user["user_id"], lines, received)
        except ValueError as error:
            self._sale_message.show(str(error), error=True)
            return
        # DB needs: the sale just saved and its lines (same as the Sales page receipt):
        #   sale_id, sale_date, cashier, total_amount, amount_received, change_amount
        #   and per line: product_name, quantity, unit_price
        self._receipt.config(state="normal")
        self._receipt.delete("1.0", "end")
        self._receipt.insert("1.0", receipt_text(data.get_sale(sale_id), data.get_sale_items(sale_id)))
        self._receipt.config(state="disabled")
        self._show_receipt()

    # ------------------------------------------------------------------ right: receipt
    def _build_receipt(self, side):
        self._receipt_view = Frame(side, bg=COLORS["white"], padx=25, pady=25)
        Label(self._receipt_view, text="Sale complete", bg=COLORS["white"], fg=COLORS["highlight"],
              font=font(SIZE["text"], bold=True)).pack(anchor="w", pady=(0, 10))
        self._receipt = Text(self._receipt_view, width=38, font=("Courier", 11), relief="flat", bg=COLORS["lightGray"],
                             fg=COLORS["darkNavy"], padx=14, pady=14, state="disabled", cursor="arrow")
        self._receipt.pack(fill="both", expand=True)
        HoverButton(self._receipt_view, "New sale", self._new_sale).pack(fill="x", pady=(15, 0))

    def _show_sale(self):
        self._receipt_view.pack_forget()
        self._sale.pack(fill="both", expand=True)
        self._refresh_cart()

    def _show_receipt(self):
        self._sale.pack_forget()
        self._receipt_view.pack(fill="both", expand=True)

    def _new_sale(self):
        self._reset_sale()
        self._load_products()  # stock changed
        self._show_sale()
