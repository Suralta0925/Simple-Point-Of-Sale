"""Small reusable widgets: buttons, text inputs, the search box."""
from pathlib import Path
from tkinter import END, Button, Entry, Frame, Label, PhotoImage, StringVar, ttk

from config import COLORS, SIZE, font

IMAGE_DIR = Path(__file__).resolve().parent.parent / "assets" / "images"
_icons = {}  # a PhotoImage must stay referenced somewhere or Tk shows nothing


def icon(name, shrink=1):
    """icon("user", 10) -> assets/images/user.png made 10x smaller (loaded once, then reused)."""
    if (name, shrink) not in _icons:
        image = PhotoImage(file=str(IMAGE_DIR / f"{name}.png"))
        _icons[(name, shrink)] = image.subsample(shrink) if shrink > 1 else image
    return _icons[(name, shrink)]


class HoverButton(Button):
    """Flat button that changes colour while the mouse is over it."""

    def __init__(self, parent, text, command=None, bg=COLORS["primary"], fg=COLORS["white"],
                 hover_bg=COLORS["secondary"], hover_fg=COLORS["white"], padx=20):
        super().__init__(parent, text=text, command=command, font=font(SIZE["smaller"]), bg=bg, fg=fg,
                         activebackground=hover_bg, activeforeground=hover_fg,
                         relief="flat", bd=0, padx=padx, pady=10, cursor="hand2")
        self.bind("<Enter>", lambda _e: self.config(bg=hover_bg, fg=hover_fg))
        self.bind("<Leave>", lambda _e: self.config(bg=bg, fg=fg))


# Ready-made looks, so pages do not repeat colours
def danger_button(parent, text, command):
    return HoverButton(parent, text, command, bg=COLORS["white"], fg=COLORS["danger"],
                       hover_bg=COLORS["danger"])


def plain_button(parent, text, command):
    return HoverButton(parent, text, command, bg=COLORS["white"], fg=COLORS["darkNavy"],
                       hover_bg=COLORS["borderGray"], hover_fg=COLORS["darkNavy"])


class Logo(Frame):
    """QUICK (navy) + MART (blue) wordmark."""

    def __init__(self, parent, size, bg=COLORS["white"]):
        super().__init__(parent, bg=bg)
        for text, color in (("QUICK", COLORS["darkNavy"]), ("MART", COLORS["primary"])):
            Label(self, text=text, font=font(size, bold=True), bg=bg, fg=color).pack(side="left")


class _LabeledInput(Frame):
    """A bold label above a bordered box (the border turns blue while typing)."""

    def __init__(self, parent, label, gap_below):
        super().__init__(parent, bg=COLORS["white"])
        self._label = Label(self, text=label, font=font(SIZE["smaller"], bold=True),
                            bg=COLORS["white"], fg=COLORS["darkNavy"])
        self._label.pack(anchor="w")
        self._box = Frame(self, bg=COLORS["white"], highlightthickness=2,
                          highlightbackground=COLORS["borderGray"], highlightcolor=COLORS["primary"])
        self._box.pack(fill="x", pady=(8, gap_below))

    def set_label(self, text):
        self._label.config(text=text)

    def _look(self, enabled):
        """Editable = white box. Read-only = grey box."""
        self._box.config(bg=COLORS["white"] if enabled else COLORS["lightGray"],
                         highlightbackground=COLORS["borderGray"] if enabled else COLORS["lightGray"])


class LabeledEntry(_LabeledInput):
    """Label + text box."""

    def __init__(self, parent, label, show=None, gap_below=10):
        super().__init__(parent, label, gap_below)
        self._entry = Entry(self._box, font=font(SIZE["smaller"]), bg=COLORS["white"], fg=COLORS["darkNavy"],
                            readonlybackground=COLORS["lightGray"], relief="flat", bd=0,
                            highlightthickness=0, show=show)
        self._entry.pack(fill="both", padx=10, pady=10)

    def get(self):
        return self._entry.get()

    def set(self, value):
        state = str(self._entry.cget("state"))
        self._entry.config(state="normal")
        self._entry.delete(0, END)
        self._entry.insert(0, "" if value is None else str(value))
        self._entry.config(state=state)

    def clear(self):
        self.set("")

    def set_enabled(self, enabled):
        self._entry.config(state="normal" if enabled else "readonly")
        self._look(enabled)

    def focus_entry(self):
        self._entry.focus_set()

    def on_enter(self, callback):
        self._entry.bind("<Return>", lambda _e: callback())

    def on_change(self, callback):
        self._entry.bind("<KeyRelease>", lambda _e: callback())


class LabeledDropdown(_LabeledInput):
    """Label + drop-down list. `options` are (text shown, value returned) pairs."""

    def __init__(self, parent, label, options=(), gap_below=10):
        super().__init__(parent, label, gap_below)
        self._var = StringVar()
        self._values = {}
        self._combo = ttk.Combobox(self._box, textvariable=self._var, state="readonly",
                                   style="Quick.TCombobox", font=font(SIZE["smaller"]))
        self._combo.pack(fill="both", padx=2, pady=2)
        self._combo.bind("<<ComboboxSelected>>", lambda _e: self._combo.selection_clear())
        self.set_options(options)

    def set_options(self, options):
        self._values = dict(options)
        self._combo.config(values=list(self._values))
        self._var.set("")

    def get(self):
        """The VALUE of the chosen option, or None when nothing is chosen."""
        return self._values.get(self._var.get())

    def set(self, value):
        for text, option in self._values.items():
            if option == value:
                self._var.set(text)
                return
        self._var.set("")

    def clear(self):
        self._var.set("")

    def set_enabled(self, enabled):
        self._combo.config(state="readonly" if enabled else "disabled")
        self._look(enabled)

    def focus_entry(self):
        self._combo.focus_set()

    def on_enter(self, callback):
        self._combo.bind("<Return>", lambda _e: callback())


class SearchBar(Frame):
    """White bar with a magnifier icon and grey hint text. `on_change` runs after every key press."""

    def __init__(self, parent, hint, on_change):
        super().__init__(parent, bg=COLORS["white"], padx=10, pady=10)
        Label(self, image=icon("search", 15), bg=COLORS["white"]).pack(side="left", padx=(0, 15))
        self._hint, self._showing_hint = hint, False
        self._entry = Entry(self, font=font(SIZE["smaller"]), bg=COLORS["white"], fg=COLORS["darkNavy"],
                            relief="flat", bd=0, highlightthickness=0)
        self._entry.pack(side="left", fill="x", expand=True)
        self._entry.bind("<FocusIn>", self._hide_hint)
        self._entry.bind("<FocusOut>", self._show_hint)
        self._entry.bind("<KeyRelease>", lambda _e: on_change())
        self._show_hint()

    def get(self):
        return "" if self._showing_hint else self._entry.get().strip()

    def _hide_hint(self, _event=None):
        if self._showing_hint:
            self._entry.delete(0, END)
            self._entry.config(fg=COLORS["darkNavy"])
            self._showing_hint = False

    def _show_hint(self, _event=None):
        if not self._entry.get():
            self._entry.insert(0, self._hint)
            self._entry.config(fg=COLORS["muted"])
            self._showing_hint = True
