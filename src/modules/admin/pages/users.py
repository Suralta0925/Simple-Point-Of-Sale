from tkinter import Frame, Label, messagebox

from config import COLORS
from ui import DataTable, PlaceholderEntry

from .base import Page

SEARCH_ICON_SHRINK = 15


class UsersPage(Page):
    COLUMNS = ("id", "username", "password", "name", "role", "actions")

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build_search_bar(app.images)
        card = Frame(self, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=30, pady=30)
        self.table = DataTable(card,app, self.COLUMNS)
        self.table.pack(fill="both", expand=True)

    def _build_search_bar(self, images) -> None:
        header = Frame(self, bg=COLORS["lightGray"], padx=30, pady=30)
        header.pack(fill="x")

        bar = Frame(header, bg="white", padx=10, pady=10)
        bar.pack(fill="x")
        Label(bar, image=images.get("search", SEARCH_ICON_SHRINK), bg="white").pack(side="left", padx=(0, 20))

        # TODO: filter the table as the user types.
        self.search_box = PlaceholderEntry(
            bar, placeholder="Search by name or username",
            bg="white", fg="black", relief="flat", bd=0, highlightthickness=0,
        )
        self.search_box.pack(side="left", fill="x", expand=True)

    def on_show(self) -> None:
        """Reload every time the page is opened, so the list is never stale."""
        result = self.app.user_service.list_users()
        if not result.success:
            messagebox.showerror("Users", result.message)
            return

        self.table.set_rows([
            (
                user.user_id,
                user.username,
                # a temporary password is shown so the admin can hand it over
                user.password_hash if user.must_change_password else "Encrypted",
                user.full_name,
                user.role_name.upper(),
            )
            for user in result.data
        ])

