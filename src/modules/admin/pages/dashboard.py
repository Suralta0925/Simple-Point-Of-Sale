from tkinter import Frame, Label

from config import COLORS, SIZE, font
from service import UserService
from ui import ImageStore

from .base import Page

CARD_ICON_SHRINK = 13
GAP = 20
OUTER = 30 - GAP // 2  # page margin minus the half-gap each widget already has

# TODO: replace these placeholders with real numbers from the database.
STATS = (
    ("currency", "Total Sales", "₱ 12,324"),
    ("sale_active", "Transactions", "1,284"),
    ("product_active", "Products", "342"),
)
PANELS = ("Cashier Sales Ranking", "Most Popular Products", "Recent Transactions")


def spread(parent: Frame, widgets: list) -> None:
    """Lay widgets out side by side in equal-width columns with a gap between them."""
    parent.rowconfigure(0, weight=1)
    for col, widget in enumerate(widgets):
        parent.columnconfigure(col, weight=1, uniform="equal")
        widget.grid(row=0, column=col, sticky="nsew", padx=GAP // 2)  # half the gap on each side


class StatCard(Frame):
    """Big number with an icon, e.g. 'Total Sales  ₱ 12,324'."""

    def __init__(self, parent, images: ImageStore, icon: str, label: str, value: str):
        super().__init__(parent, bg="white", height=130, padx=30, pady=30)
        self.propagate(False)  # keep the fixed height

        Label(
            self, image=images.get(icon, CARD_ICON_SHRINK),
            bg=COLORS["primary"], width=50, height=50,
        ).pack(side="left", padx=(0, 20))

        text = Frame(self, bg="white")
        text.pack(side="left", fill="both")
        Label(text, text=label, font=font(SIZE["text"]), fg=COLORS["darkerGray"], bg="white").pack(anchor="w")
        Label(text, text=value, font=font(SIZE["text2"], bold=True), fg="black", bg="white").pack(anchor="w")

class RecordPanel(Frame):
    """A white list panel with a title (e.g. 'Recent Transactions')."""

    def __init__(self, parent,service : UserService, title: str):
        super().__init__(parent, bg="white", padx=10, pady=20)
        Label(self, text=title, bg="white", fg="black", font=font(SIZE["smaller"], bold=True)).pack(pady=(0,30))

        self.body = Frame(self, bg="white")  # rows will go here once the data is connected
        self.body.pack(fill="both", expand=True)
        if title == PANELS[0]:
            for idx, user in enumerate(service.CashierRanking().data,1):
                column = Frame(self.body, padx=10, bg="white", bd=1,borderwidth=2)
                Label(column, text=str(idx), bg="white", fg="black",font=('Arial', 15, 'bold')).pack(side="left")
                Label(column, text=user.full_name, bg="white", fg="black",font=('Arial', 15)).pack(side="left", padx=20)
                Label(column, text=f"₱ {str(user.total_sales)}", bg="white", fg="black",font=('Arial', 15, 'bold')).pack(side="right")
                column.pack(fill='x')


class DashboardPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        header = Frame(self, bg=COLORS["lightGray"], padx=OUTER, pady=30)
        header.pack(fill="x")
        spread(header, [StatCard(header, app.images, *stat) for stat in STATS])

        body = Frame(self, bg=COLORS["lightGray"], padx=OUTER, pady=30)
        body.pack(fill="both", expand=True)
        spread(body, [RecordPanel(body, app.user_service,title) for title in PANELS])
