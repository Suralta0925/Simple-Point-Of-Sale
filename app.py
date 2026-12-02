"""QuickMart POS - run with:  python app.py"""
from tkinter import Tk

from config import APP_TITLE, COLORS, WINDOW_SIZE
from ui.admin import AdminScreen
from ui.cashier import CashierScreen
from ui.login import LoginScreen
from ui.table import apply_styles


class App:
    """Owns the window, knows who is signed in, and swaps the whole screen."""

    def __init__(self):
        self.root = Tk()
        self.root.title(APP_TITLE)
        self.root.configure(bg=COLORS["lightGray"])
        width = min(WINDOW_SIZE[0], self.root.winfo_screenwidth() - 80)
        height = min(WINDOW_SIZE[1], self.root.winfo_screenheight() - 120)
        self.root.geometry(f"{width}x{height}+{(self.root.winfo_screenwidth() - width) // 2}+"
                           f"{max((self.root.winfo_screenheight() - height) // 2 - 20, 0)}")
        self.root.minsize(1100, 650)
        apply_styles(self.root)

        self.user = None   # the signed-in user: {user_id, username, first_name, last_name, role}
        self._screen = None
        self._show(LoginScreen)

    def sign_in(self, user):
        self.user = user
        self._show(AdminScreen if user["role"] == "admin" else CashierScreen)

    def sign_out(self):
        self.user = None
        self._show(LoginScreen)

    def _show(self, screen_class):
        old, self._screen = self._screen, screen_class(self.root, self)
        self._screen.pack(fill="both", expand=True)
        if old is not None:
            old.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
