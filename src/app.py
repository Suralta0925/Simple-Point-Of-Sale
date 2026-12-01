"""QuickMart POS: application entry point.   Run with:  python app.py"""
from tkinter import Tk, TclError, messagebox

from config import settings
from core import ScreenManager, Session
from database import Database, DatabaseError
from modules.admin import AdminView
from modules.auth import LoginView
from modules.cashier import CashierView
from service import ProductService, UserService
from ui import ImageStore, apply_styles


class App:
    """Creates the shared objects once and handles moving between screens."""

    SCREENS = {
        "login": LoginView,
        "admin": AdminView,
        "cashier": CashierView,
    }

    def __init__(self, root: Tk):
        self.root = root
        self._configure_window()
        apply_styles(root)

        # shared objects: created once, reached by every screen through `app`
        self.images = ImageStore()
        self.images.preload()
        self.db = Database()
        self.session = Session()
        self.user_service = UserService(self.db)
        self.product_service = ProductService(self.db)
        self.screens = ScreenManager(root, self)

    def _configure_window(self) -> None:
        width, height = settings.WINDOW_SIZE
        x = max((self.root.winfo_screenwidth() - width) // 2, 0)
        y = max((self.root.winfo_screenheight() - height) // 2, 0)
        self.root.title(settings.APP_TITLE)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def start(self) -> None:
        self.navigate("login")

    def navigate(self, name: str) -> None:
        """Switch screens by name: app.navigate("admin")."""
        self.screens.show(self.SCREENS[name])


def show_when_ready(root: Tk) -> None:
    """Show the window only after its first layout/draw pass has finished.

    A hidden (withdrawn) window is never laid out, so simply un-hiding it would flash a
    blank frame while the layout happens. Instead we map it fully transparent, let Tk
    lay out and draw everything, then make it visible.
    (If the desktop can't do transparency we just show the window normally.)
    """
    try:
        root.attributes("-alpha", 0.0)
    except TclError:
        root.deiconify()
        return
    try:
        root.deiconify()
        root.update()  # layout + first draw happen here, invisibly
    finally:
        root.attributes("-alpha", 1.0)


def main() -> None:
    root = Tk()
    root.withdraw()  # stay hidden while we build everything
    try:
        app = App(root)
    except DatabaseError as exc:
        messagebox.showerror(
            "Cannot connect to MariaDB",
            f"{exc}\n\nCheck that MariaDB is running and that the database name, user and password "
            "in src/config/db_config.py are correct.",
        )
        root.destroy()
        return
    app.start()
    show_when_ready(root)
    root.mainloop()


if __name__ == "__main__":
    main()
