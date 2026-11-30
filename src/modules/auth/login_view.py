from tkinter import Frame, Label

from config import COLORS, SIZE, font, settings
from core import BaseScreen
from models import LoginUser
from ui import HoverButton, LabeledEntry, Logo

PANEL_PAD = 40
ACCENT_BAR_SIZE = (100, 4)  # (width, height)
ERROR_FG = "#C0392B"


class LoginView(BaseScreen):
    def __init__(self, master, app):
        super().__init__(master, app)

        # Two equal-width columns: brand panel | login form
        self.columnconfigure((0, 1), weight=1, uniform="half")
        self.rowconfigure(0, weight=1)
        self._build_brand_panel().grid(row=0, column=0, sticky="nsew")
        self._build_form_panel().grid(row=0, column=1, sticky="nsew")

        self.username.focus_entry()

    # ------------------------------------------------------------ brand panel
    def _build_brand_panel(self) -> Frame:
        panel = Frame(self, bg=COLORS["primary"])
        content = Frame(panel, bg=COLORS["primary"])
        content.pack(fill="both", expand=True, padx=PANEL_PAD, pady=PANEL_PAD)

        def brand_label(text, size, bold=False, **pack_args):
            Label(
                content, text=text, font=font(size, bold),
                bg=COLORS["primary"], fg=COLORS["white"], justify="left",
            ).pack(anchor="w", **pack_args)

        brand_label("RETAIL POINT OF SALE", SIZE["text"], bold=True, pady=(0, 10))
        brand_label("Every sale,\ncounted.", SIZE["title"], bold=True, pady=(0, 20))

        width, height = ACCENT_BAR_SIZE
        Frame(content, bg=COLORS["secondary"], width=width, height=height).pack(anchor="w", pady=(2, 30))

        brand_label("Fast checkouts for your cashiers. Clear numbers\nfor your business.", SIZE["text"])
        return panel

    # ------------------------------------------------------------- form panel
    def _build_form_panel(self) -> Frame:
        panel = Frame(self, bg=COLORS["lightGray"])

        card = Frame(
            panel, bg=COLORS["white"],
            highlightbackground=COLORS["borderGray"], highlightthickness=2,
        )
        card.place(relx=0.5, rely=0.5, relwidth=0.8, relheight=0.8, anchor="center", bordermode="outside")

        form = Frame(card, bg=COLORS["white"])
        form.pack(fill="both", expand=True, padx=PANEL_PAD, pady=PANEL_PAD)

        self._build_header(form)
        self._build_fields(form)
        self._build_actions(form)
        return panel

    def _build_header(self, form: Frame) -> None:
        Logo(form, SIZE["subtitle"]).pack(anchor="w")

        Label(
            form, text="POINT OF SALE", font=font(SIZE["smaller"], bold=True),
            bg=COLORS["white"], fg=COLORS["darkNavy"], justify="left",
        ).pack(anchor="w", padx=10, pady=(10, 60))

        Frame(form, bg=COLORS["borderGray"], height=2).pack(fill="x", pady=(2, 30))

        Label(
            form, text="Sign in to your account", font=font(SIZE["text2"], bold=True),
            bg=COLORS["white"], fg=COLORS["darkNavy"],
        ).pack(anchor="w")

        Label(
            form, text="Use the credentials issued by your administrator.", font=font(SIZE["smaller"]),
            bg=COLORS["white"], fg=COLORS["darkerGray"],
        ).pack(anchor="w", pady=(0, 30))

    def _build_fields(self, form: Frame) -> None:
        self.username = LabeledEntry(form, "Username")
        self.password = LabeledEntry(form, "Password", show="*", gap_below=20)
        self.username.pack(fill="x")
        self.password.pack(fill="x")

        # Pressing Enter in either field submits the form
        self.username.on_enter(self.login)
        self.password.on_enter(self.login)

    def _build_actions(self, form: Frame) -> None:
        self.error_label = Label(
            form, text="", font=font(SIZE["smaller"]),
            bg=COLORS["white"], fg=ERROR_FG, anchor="w", justify="left",
        )
        self.error_label.pack(fill="x", pady=(0, 10))

        HoverButton(form, "Sign In", self.login).pack(fill="x", pady=10)

    # --------------------------------------------------------------- behavior
    def _show_error(self, message: str) -> None:
        self.error_label.config(text=message)

    def login(self) -> None:
        if settings.DEBUG_SKIP_LOGIN:
            self.app.navigate("admin")
            return

        username = self.username.get().strip()
        password = self.password.get()
        if not username or not password:
            self._show_error("Enter your username and password.")
            return

        result = self.app.user_service.login(LoginUser(username=username, password=password))
        if not result.success:
            self._show_error(result.message)
            self.password.clear()
            self.password.focus_entry()
            return

        user = result.data
        self.app.session.login(user)

        # TODO: if user.must_change_password, show a "choose a new password" screen first.
        self.app.navigate("admin" if user.role_name == "admin" else "cashier")
