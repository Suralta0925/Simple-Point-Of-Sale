"""The details panel next to a table. It has three states:

    add   nothing selected  -> empty, editable inputs and an "Add" button
    view  a row is selected -> that record's details (read-only) with "Edit" and "Delete" buttons
    edit  after "Edit"      -> editable inputs with "Save changes" and "Cancel" buttons

The form does not know about services. The page passes callbacks that do the real work and return
an error message (str) or None when it worked. Saving and deleting first ask "are you sure?" in an
inline MessageBox (no pop-up windows).
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from tkinter import Frame, Label
from typing import Callable, Mapping, Sequence

from config import COLORS, SIZE, font
from ui.hover_button import HoverButton
from ui.message_box import MessageBox
from ui.widgets import LabeledDropdown, LabeledEntry

ADD, VIEW, EDIT = "add", "view", "edit"


@dataclass
class Field:
    name: str                 # key in the dict the form hands back
    label: str                # text above the input
    type: str = "entry"       # "entry" | "password" | "dropdown"
    options: list = dc_field(default_factory=list)  # dropdown: [(label shown, value returned), ...]


class RecordForm(Frame):
    def __init__(
        self,
        parent,
        noun: str,                                              # "user" -> "Add user", "Edit user"
        fields: Sequence[Field],
        on_add: Callable[[dict], str | None],
        on_save: Callable[[int, dict], str | None],
        on_delete: Callable[[int], str | None],
        confirm_label: Callable[[dict], str] = lambda values: "this record",
        edit_labels: Mapping[str, str] | None = None,           # field name -> label to use while editing
        hidden_in_view: Sequence[str] = (),                     # fields not shown while just viewing
    ):
        super().__init__(parent, bg=COLORS["white"], padx=30, pady=30)
        self._noun = noun
        self._on_add, self._on_save, self._on_delete = on_add, on_save, on_delete
        self._confirm_label = confirm_label  # values -> name used in questions, e.g. "Maria Santos"
        self._fields = {f.name: f for f in fields}
        self._edit_labels = dict(edit_labels or {})
        self._hidden_in_view = set(hidden_in_view)
        self._mode = ADD
        self._record_id: int | None = None
        self._saved: dict = {}  # the values last loaded, so Cancel can put them back

        self._title = Label(self, bg=COLORS["white"], fg=COLORS["darkNavy"], font=font(SIZE["text2"], bold=True))
        self._title.pack(anchor="w", pady=(0, 20))

        body = Frame(self, bg=COLORS["white"])
        body.pack(fill="x")
        body.columnconfigure(0, weight=1)
        self._inputs: dict[str, LabeledEntry | LabeledDropdown] = {}
        for row, f in enumerate(fields):
            if f.type == "dropdown":
                widget = LabeledDropdown(body, f.label, f.options)
            else:
                widget = LabeledEntry(body, f.label, show="•" if f.type == "password" else None)
            widget.grid(row=row, column=0, sticky="ew")
            widget.on_enter(self._enter_pressed)
            self._inputs[f.name] = widget

        self._message = MessageBox(self, on_busy=self._busy)
        self._message.pack(fill="x", pady=(0, 10))

        self._buttons = Frame(self, bg=COLORS["white"])
        self._buttons.pack(fill="x", side="bottom")
        self._add_button = HoverButton(self._buttons, f"Add {noun}", self._add)
        self._edit_button = HoverButton(self._buttons, f"Edit {noun}", self._start_edit)
        self._delete_button = HoverButton(
            self._buttons, f"Delete {noun}", self._delete,
            bg=COLORS["white"], hover_bg=COLORS["danger"], fg=COLORS["danger"],
        )
        self._save_button = HoverButton(self._buttons, "Save changes", self._save)
        self._cancel_button = HoverButton(
            self._buttons, "Cancel", self._cancel,
            bg=COLORS["white"], hover_bg=COLORS["borderGray"], fg=COLORS["darkNavy"],
        )
        self.show_empty()

    # ------------------------------------------------------------------ public
    @property
    def record_id(self) -> int | None:
        return self._record_id

    @property
    def mode(self) -> str:
        return self._mode

    def values(self) -> dict:
        """What is typed in the inputs: text for entries, the chosen VALUE for drop-downs."""
        return {name: widget.get() for name, widget in self._inputs.items()}

    def set_options(self, name: str, options) -> None:
        """Fill a drop-down at run time (e.g. categories loaded from the database)."""
        widget = self._inputs[name]
        current = widget.get()
        widget.set_options(options)
        widget.set(current)

    def show_empty(self, note: str = "") -> None:
        """Nothing selected: empty inputs, ready to add a new record."""
        self._record_id = None
        self._saved = {}
        for widget in self._inputs.values():
            widget.clear()
        self._set_mode(ADD)
        self._say(note, ok=True)

    def show_record(self, record_id: int, values: Mapping[str, object]) -> None:
        """A row was selected: show its details, read-only."""
        self._record_id = record_id
        self._saved = dict(values)
        self._load(self._saved)
        self._set_mode(VIEW)
        self._say("")

    def note(self, text: str) -> None:
        """Show a green confirmation under the inputs."""
        self._say(text, ok=True)

    def focus_first(self) -> None:
        for widget in self._inputs.values():
            widget.focus_entry()
            break

    # ------------------------------------------------------------------ modes
    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        editable = mode in (ADD, EDIT)
        self._title.config(text={ADD: f"Add {self._noun}", VIEW: f"{self._noun.capitalize()} details",
                                 EDIT: f"Edit {self._noun}"}[mode])
        for name, widget in self._inputs.items():
            widget.set_enabled(editable)
            widget.set_label(self._edit_labels.get(name, self._fields[name].label) if mode == EDIT
                             else self._fields[name].label)
            if name in self._hidden_in_view and mode == VIEW:
                widget.grid_remove()
            else:
                widget.grid()

        for button in self._buttons.winfo_children():
            button.pack_forget()
        shown = {
            ADD: [self._add_button],
            VIEW: [self._edit_button, self._delete_button],
            EDIT: [self._save_button, self._cancel_button],
        }[mode]
        for index, button in enumerate(shown):
            button.pack(side="left", fill="x", expand=True, padx=(0 if index == 0 else 10, 0))

    def _load(self, values: Mapping[str, object]) -> None:
        for name, widget in self._inputs.items():
            widget.set(values.get(name, ""))

    def _say(self, text: str, ok: bool = False) -> None:
        self._message.tell(text, ok=ok)

    def _busy(self, asking: bool) -> None:
        """While a Yes/No question is showing, hide the normal buttons so there is one clear choice."""
        if asking:
            self._buttons.pack_forget()
        else:
            self._buttons.pack(fill="x", side="bottom")

    # ----------------------------------------------------------------- actions
    def _enter_pressed(self) -> None:
        if self._mode == ADD:
            self._add()
        elif self._mode == EDIT:
            self._save()

    def _add(self) -> None:
        error = self._on_add(self.values())
        if error:
            self._say(error, ok=False)
        # on success the page has already called show_empty(note) for us

    def _start_edit(self) -> None:
        self._set_mode(EDIT)
        self._say("")
        self.focus_first()

    def _save(self) -> None:
        values = self.values()
        self._message.ask(
            f"Save changes to {self._confirm_label(values)}?",
            on_yes=lambda: self._do_save(values), yes_text="Save",
        )

    def _do_save(self, values: dict) -> None:
        error = self._on_save(self._record_id, values)
        if error:
            self._say(error, ok=False)
        # on success the page has already called show_record(...) with the saved values

    def _cancel(self) -> None:
        self._load(self._saved)
        self._set_mode(VIEW)
        self._say("")

    def _delete(self) -> None:
        record_id = self._record_id
        self._message.ask(
            f"Delete {self._confirm_label(self._saved)}? This cannot be undone.",
            on_yes=lambda: self._do_delete(record_id), yes_text="Delete", danger=True,
        )

    def _do_delete(self, record_id: int) -> None:
        error = self._on_delete(record_id)
        if error:
            self._say(error, ok=False)
        # on success the page has already called show_empty(note) for us
