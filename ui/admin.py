from tkinter import Button, Frame, Label

from config import COLORS, SIZE, font
from ui.pages.dashboard import DashboardPage
from ui.pages.products import ProductsPage
from ui.pages.sales import SalesPage
from ui.pages.users import UsersPage
from ui.widgets import Logo, danger_button, icon

SIDEBAR_WIDTH = 300
ICON_SHRINK = 10  # the icon files are 500x500

# (button text, icon file, page): add a line here to add a sidebar entry
NAV_ITEMS = (("Dashboard", "dashboard", DashboardPage), ("Users", "user", UsersPage),
             ("Products", "product", ProductsPage), ("Sales", "sale", SalesPage))


class SidebarButton(Button):
    """Icon + label. Blue while its page is open, light blue under the mouse."""

    def __init__(self, parent, icon_name, text, command):
        self._icons = {False: icon(icon_name, ICON_SHRINK), True: icon(f"{icon_name}_active", ICON_SHRINK)}
        super().__init__(parent, text=text, command=command, font=font(SIZE["text2"]), compound="left",
                         anchor="w", justify="left", cursor="hand2", relief="flat", overrelief="flat",
                         borderwidth=0, highlightthickness=0, takefocus=False)
        self._active = False
        self.bind("<Enter>", lambda _e: not self._active and self.config(bg=COLORS["selected"]))
        self.bind("<Leave>", lambda _e: not self._active and self.config(bg=COLORS["white"]))
        self.set_active(False)

    def set_active(self, active):
        self._active = active
        bg, fg = (COLORS["primary"], "white") if active else (COLORS["white"], "black")
        self.config(image=self._icons[active], bg=bg, fg=fg, activebackground=bg, activeforeground=fg)


class AdminScreen(Frame):
    """Sidebar on the left, the open page on the right."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["white"])
        self.app = app
        self._pages, self._buttons, self._current = {}, {}, None

        sidebar = Frame(self, bg=COLORS["white"], width=SIDEBAR_WIDTH)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        Logo(sidebar, SIZE["subtitle"] - 5).pack(anchor="w", padx=50, pady=(30, 0))
        Label(sidebar, text="ADMINISTRATOR", bg=COLORS["white"], fg=COLORS["darkNavy"],
              font=font(SIZE["text"])).pack(pady=(0, 60))
        for text, icon_name, page_cls in NAV_ITEMS:
            button = SidebarButton(sidebar, icon_name, text, lambda page_cls=page_cls: self.show_page(page_cls))
            button.pack(fill="x", anchor="w")
            self._buttons[page_cls] = button

        footer = Frame(sidebar, bg=COLORS["white"], padx=30, pady=30)
        footer.pack(side="bottom", fill="x")
        Label(footer, text=f"{app.user['first_name']} {app.user['last_name']}", bg=COLORS["white"],
              fg=COLORS["darkNavy"], font=font(SIZE["smaller"], bold=True)).pack(anchor="w", pady=(0, 10))
        danger_button(footer, "Sign out", app.sign_out).pack(fill="x")

        self.content = Frame(self, bg=COLORS["lightGray"])
        self.content.pack(side="right", fill="both", expand=True)
        self.show_page(DashboardPage)

    def show_page(self, page_cls):
        if self._current is not None:
            self._buttons[self._current].set_active(False)
        self._buttons[page_cls].set_active(True)
        self._current = page_cls

        # a page is built the first time it is opened, then kept and re-used
        page = self._pages.get(page_cls)
        if page is None:
            page = self._pages[page_cls] = page_cls(self.content, self.app)
        page.on_show()
        page.place(relwidth=1, relheight=1)
        page.tkraise()
