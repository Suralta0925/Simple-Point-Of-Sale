"""ttk styling (tables and dropdowns). Called once by App, before any screen is built."""
from tkinter import ttk

from config import COLORS, SIZE, font

TABLE_ROW_HEIGHT = 38


def apply_styles(root) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")  # the only built-in theme that honours our colours on every OS

    style.configure(
        "Quick.Treeview", background=COLORS["white"], fieldbackground=COLORS["white"],
        foreground=COLORS["darkNavy"], rowheight=TABLE_ROW_HEIGHT, borderwidth=0,
        font=font(SIZE["smaller"]),
    )
    style.map(
        "Quick.Treeview",
        background=[("selected", COLORS["selected"])],
        foreground=[("selected", COLORS["darkNavy"])],
    )
    style.configure(
        "Quick.Treeview.Heading", background=COLORS["lightGray"], foreground=COLORS["muted"],
        relief="flat", padding=(10, 10), font=font(SIZE["smaller"], bold=True),
    )
    style.map("Quick.Treeview.Heading", background=[("active", COLORS["lightGray"])])
    style.layout("Quick.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no outer border

    style.configure(
        "Quick.TCombobox", fieldbackground=COLORS["white"], background=COLORS["white"],
        foreground=COLORS["darkerGray"], arrowcolor=COLORS["muted"], borderwidth=0,
        padding=8, selectbackground=COLORS["white"], selectforeground=COLORS["darkerGray"],
    )
    style.map(
        "Quick.TCombobox",
        fieldbackground=[("disabled", COLORS["lightGray"]), ("readonly", COLORS["white"])],
        foreground=[("disabled", COLORS["darkNavy"])],
        arrowcolor=[("disabled", COLORS["lightGray"])],
        background=[("disabled", COLORS["lightGray"])],
    )
    # the drop-down list itself is a plain Tk listbox
    root.option_add("*TCombobox*Listbox.font", font(SIZE["smaller"]))
    root.option_add("*TCombobox*Listbox.selectBackground", COLORS["primary"])
