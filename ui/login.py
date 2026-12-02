from tkinter import Frame, Label

import sample_data as data  # DB: replace with your own module (see sample_data.py)
from config import COLORS, SIZE, font
from ui.message_area import MessageArea
from ui.widgets import HoverButton, LabeledEntry, Logo


class LoginScreen(Frame):
    """A white card in the middle of the window. No sidebar."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["lightGray"])
        self.app = app

        card = Frame(self, bg=COLORS["white"], highlightbackground=COLORS["borderGray"], highlightthickness=2,
                     padx=50, pady=45)
        card.place(relx=0.5, rely=0.5, anchor="center")

        Logo(card, SIZE["subtitle"]).pack()
        Label(card, text="POINT OF SALE", bg=COLORS["white"], fg=COLORS["muted"],
              font=font(SIZE["smaller"], bold=True)).pack(pady=(0, 30))
        Label(card, text="Sign in to your account", bg=COLORS["white"], fg=COLORS["darkNavy"],
              font=font(SIZE["text2"], bold=True)).pack(anchor="w", pady=(0, 15))

        self.username = LabeledEntry(card, "Username")
        self.password = LabeledEntry(card, "Password", show="•", gap_below=15)
        self.username.pack(fill="x")
        self.password.pack(fill="x")
        for box in (self.username, self.password):
            box.on_enter(self.sign_in)

        self.message = MessageArea(card, width=340)
        self.message.pack(fill="x", pady=(0, 10))
        HoverButton(card, "Sign in", self.sign_in).pack(fill="x")

        # SAMPLE DATA hint: delete this label when the database is connected.
        Label(card, text="Demo logins: admin / admin123  or  cashier / cashier123", bg=COLORS["white"],
              fg=COLORS["muted"], font=font(SIZE["smaller"] - 1)).pack(pady=(20, 0))
        self.username.focus_entry()

    def sign_in(self):
        if self.message.is_open:
            return
        username, password = self.username.get().strip(), self.password.get()
        if not username or not password:
            self.message.show("Enter your username and password.", error=True)
            return
        # DB needs: the ACTIVE user with this username -> user_id, username, first_name, last_name,
        #   role ('admin' / 'cashier'), plus a check of the password against users.password_hash.
        #   Return None when the username or password is wrong.
        user = data.login(username, password)
        if user is None:
            self.password.clear()
            self.message.show("Wrong username or password.", error=True, on_ok=self.password.focus_entry)
            return
        self.app.sign_in(user)
