"""Small reusable widgets. Each one is a normal Tk widget with our styling built in."""
from __future__ import annotations

from tkinter import END, Entry, Frame, Label, StringVar, ttk
from typing import Callable

from config import COLORS, SIZE, font
from ui.hover_button import HoverButton  # noqa: F401  (re-exported by ui/__init__)


class Logo(Frame):
    """QUICK (navy) + MART (blue) wordmark."""

    def __init__(self, parent, size: int, bg: str = COLORS["white"]):
        super().__init__(parent, bg=bg)
        for text, color in (("QUICK", COLORS["darkNavy"]), ("MART", COLORS["primary"])):
            Label(self, text=text, font=font(size, bold=True), bg=bg, fg=color).pack(side="left", anchor="nw")


class _LabeledInput(Frame):
    """A bold label above a bordered input box (the border turns blue while typing).
    Subclasses put their input widget in `self._box`."""

    def __init__(self, parent, label: str, gap_below: int):
        super().__init__(parent, bg=COLORS["white"])
        self._label = Label(
            self, text=label, font=font(SIZE["smaller"], bold=True),
            bg=COLORS["white"], fg=COLORS["darkerGray"],
        )
        self._label.pack(anchor="w")

        self._box = Frame(
            self, bg=COLORS["white"], highlightthickness=2,
            highlightbackground=COLORS["borderGray"],  # ring when not focused
            highlightcolor=COLORS["primary"],          # ring when focused
        )
        self._box.pack(fill="x", pady=(10, gap_below))

    def set_label(self, text: str) -> None:
        self._label.config(text=text)

    def _look(self, enabled: bool) -> None:
        """Editable = white box; read-only = grey box with a lighter border."""
        self._box.config(
            bg=COLORS["white"] if enabled else COLORS["lightGray"],
            highlightbackground=COLORS["borderGray"] if enabled else COLORS["lightGray"],
        )


class LabeledEntry(_LabeledInput):
    """Label + text box."""

    def __init__(self, parent, label: str, show: str | None = None, gap_below: int = 10):
        super().__init__(parent, label, gap_below)
        self._entry = Entry(
            self._box, font=font(SIZE["smaller"]), bg=COLORS["white"], fg=COLORS["darkerGray"],
            readonlybackground=COLORS["lightGray"], disabledforeground=COLORS["darkerGray"],
            relief="flat", bd=0, highlightthickness=0, show=show,
        )
        self._entry.pack(fill="both", padx=10, pady=10)

    def get(self) -> str:
        return self._entry.get()

    def set(self, value: object) -> None:
        state = str(self._entry.cget("state"))
        self._entry.config(state="normal")
        self._entry.delete(0, END)
        self._entry.insert(0, "" if value is None else str(value))
        self._entry.config(state=state)

    def clear(self) -> None:
        self.set("")

    def set_enabled(self, enabled: bool) -> None:
        """Disabled = the text can still be read and copied, but not changed."""
        self._entry.config(state="normal" if enabled else "readonly")
        self._look(enabled)

    def focus_entry(self) -> None:
        self._entry.focus_set()

    def on_enter(self, callback: Callable[[], None]) -> None:
        self._entry.bind("<Return>", lambda _e: callback())


class LabeledDropdown(_LabeledInput):
    """Label + drop-down list. `options` are (label shown, value returned) pairs."""

    def __init__(self, parent, label: str, options=(), gap_below: int = 10):
        super().__init__(parent, label, gap_below)
        self._var = StringVar()
        self._values: dict[str, object] = {}
        self._combo = ttk.Combobox(
            self._box, textvariable=self._var, state="readonly", style="Quick.TCombobox",
            font=font(SIZE["smaller"]),
        )
        self._combo.pack(fill="both", padx=2, pady=2)
        self._combo.bind("<<ComboboxSelected>>", lambda _e: self._combo.selection_clear())
        self.set_options(options)

    def set_options(self, options) -> None:
        pairs = [o if isinstance(o, tuple) else (str(o), o) for o in options]
        self._values = {label: value for label, value in pairs}
        self._combo.config(values=[label for label, _ in pairs])
        self._var.set("")

    def get(self):
        """The VALUE of the chosen option, or None if nothing is chosen."""
        return self._values.get(self._var.get())

    def set(self, value: object) -> None:
        for label, option in self._values.items():
            if option == value or label == value:
                self._var.set(label)
                return
        self._var.set("")

    def clear(self) -> None:
        self._var.set("")

    def set_enabled(self, enabled: bool) -> None:
        self._combo.config(state="readonly" if enabled else "disabled")
        self._look(enabled)

    def focus_entry(self) -> None:
        self._combo.focus_set()

    def on_enter(self, callback: Callable[[], None]) -> None:
        self._combo.bind("<Return>", lambda _e: callback())


class PlaceholderEntry(Entry):
    """Entry that shows grey hint text until you click into it."""

    def __init__(self, parent, placeholder: str, placeholder_color: str = "grey", **kwargs):
        super().__init__(parent, **kwargs)
        self._placeholder = placeholder
        self._placeholder_color = placeholder_color
        self._normal_color = self.cget("fg")
        self._showing_placeholder = False

        self.bind("<FocusIn>", self._hide_placeholder)
        self.bind("<FocusOut>", self._show_placeholder)
        self._show_placeholder()

    def get(self) -> str:
        return "" if self._showing_placeholder else super().get()

    def _hide_placeholder(self, _event=None) -> None:
        if self._showing_placeholder:
            self.delete(0, END)
            self.config(fg=self._normal_color)
            self._showing_placeholder = False

    def _show_placeholder(self, _event=None) -> None:
        if not super().get():
            self.insert(0, self._placeholder)
            self.config(fg=self._placeholder_color)
            self._showing_placeholder = True
