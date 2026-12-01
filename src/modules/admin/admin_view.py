from tkinter import Frame, Label

from config import COLORS, SIZE, font
from core import BaseScreen
from ui import Logo, HoverButton, MessageBox

from .pages import DashboardPage, Page, ProductsPage, SalesPage, UsersPage
from .sidebar import SidebarButton

SIDEBAR_WIDTH = 320

# (button text, icon file name, page class): add a line here to add a sidebar entry
NAV_ITEMS = (
    ("Dashboard", "dashboard", DashboardPage),
    ("Users", "user", UsersPage),
    ("Products", "product", ProductsPage),
    ("Sales", "sale", SalesPage),
)


class AdminView(BaseScreen):
    def __init__(self, master, app):
        super().__init__(master, app, bg=COLORS["white"])
        self._pages: dict[type[Page], Page] = {}
        self._buttons: dict[type[Page], SidebarButton] = {}
        self._current: type[Page] | None = None
        self.app = app
        self._build_sidebar()
        self.content = Frame(self, bg=COLORS["white"])
        self.content.pack(side="right", fill="both", expand=True)

        self.show_page(DashboardPage)

    def _build_sidebar(self) -> None:
        sidebar = Frame(self, bg="white", width=SIDEBAR_WIDTH)
        sidebar.pack(side="left", fill="y")
        sidebar.propagate(False)  # keep the fixed width

        Logo(sidebar, SIZE["subtitle"] - 5).pack(anchor="w", padx=50, pady=(30, 0))
        Label(
            sidebar, text="ADMINISTRATOR", bg="white", fg=COLORS["darkerGray"], font=font(SIZE["text"]),
        ).pack(pady=(0, 100))

        for text, icon, page_cls in NAV_ITEMS:
            button = SidebarButton(
                sidebar, self.app.images, icon, text,
                command=lambda page_cls=page_cls: self.show_page(page_cls),
            )
            button.pack(fill="x", anchor="w")
            self._buttons[page_cls] = button

        HoverButton(
            sidebar,
            hover_bg='red',
            bg='white',
            fg='black',
            text="Logout",
            command=lambda s=sidebar: self.logout(s)
        ).pack(side='bottom', fill='x')


    def logout(self, parent):

        def logout():
            if self.app.session.user is not None:
                self.app.session.logout()
            self.app.navigate("login")

        message = MessageBox(parent)
        message.ask("Are you sure you want to logout?", on_yes=logout,danger=True)
        message.pack()




    def show_page(self, page_cls: type[Page]) -> None:
        if page_cls is self._current:
            return

        if self._current is not None:
            self._buttons[self._current].set_active(False)
        self._buttons[page_cls].set_active(True)
        self._current = page_cls

        # Pages are created the first time they're opened, then kept and re-used.
        page = self._pages.get(page_cls)
        if page is None:
            page = self._pages[page_cls] = page_cls(self.content, self.app)
        page.on_show()
        page.place(relwidth=1, relheight=1)
        page.tkraise()
