from tkinter import Button

from config import COLORS, SIZE, font
from ui import ImageStore

ICON_SHRINK = 10  # icons are 500x500 files; shrink them 10x for the sidebar


class SidebarButton(Button):
    """A sidebar row: icon + label. Highlighted in blue while its page is open."""

    def __init__(self, parent, images: ImageStore, icon: str, text: str, command):
        # one icon per state, built once and kept on the button
        self._icons = {
            False: images.get(icon, ICON_SHRINK),
            True: images.get(f"{icon}_active", ICON_SHRINK),
        }
        super().__init__(
            parent, text=text, command=command, font=font(SIZE["text2"]),
            compound="left", anchor="w", justify="left",
            cursor="hand2", relief="flat", overrelief="flat",
            borderwidth=0, highlightthickness=0, takefocus=False,
        )
        self.set_active(False)

    def set_active(self, active: bool) -> None:
        bg, fg = (COLORS["primary"], "white") if active else ("white", "black")
        self.config(
            image=self._icons[active], bg=bg, fg=fg,
            activebackground=bg, activeforeground=fg,
        )
