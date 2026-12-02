"""The details panel next to a table. Three states:

    add   nothing selected  -> empty inputs and an [Add] button
    view  a row is selected -> that record's details (read-only) with [Edit] and [Delete]
    edit  after [Edit]      -> editable inputs with [Save changes] and [Cancel]

Saving and deleting first ask "are you sure?" in the message area. The form knows nothing about the
database: the page gives it three functions (on_add, on_save, on_delete) that do the real work and
raise ValueError("readable sentence") when something is wrong.
"""
from collections import namedtuple
from tkinter import Frame, Label

from config import COLORS, SIZE, font
from ui.message_area import MessageArea
from ui.widgets import HoverButton, LabeledDropdown, LabeledEntry, danger_button, plain_button

# kind: "entry", "password" or "dropdown" (options = [(text shown, value), ...])
Field = namedtuple("Field", "name label kind options", defaults=("entry", ()))

ADD, VIEW, EDIT = "add", "view", "edit"


class RecordForm(Frame):
    def __init__(self, parent, noun, fields, on_add, on_save, on_delete, record_name,
                 edit_labels=None, hidden_in_view=()):
        """noun "user" -> "Add user", "Edit user". record_name(values) -> text used in questions."""
        super().__init__(parent, bg=COLORS["white"], padx=30, pady=30)
        self._noun, self._fields = noun, {f.name: f for f in fields}
        self._on_add, self._on_save, self._on_delete = on_add, on_save, on_delete
        self._record_name = record_name
        self._edit_labels, self._hidden_in_view = dict(edit_labels or {}), set(hidden_in_view)
        self._mode, self._record_id, self._saved = ADD, None, {}

        self._title = Label(self, bg=COLORS["white"], fg=COLORS["darkNavy"], font=font(SIZE["text2"], bold=True))
        self._title.pack(anchor="w", pady=(0, 20))

        body = Frame(self, bg=COLORS["white"])
        body.pack(fill="x")
        body.columnconfigure(0, weight=1)
        self._inputs = {}
        for row, field in enumerate(fields):
            if field.kind == "dropdown":
                widget = LabeledDropdown(body, field.label, field.options)
            else:
                widget = LabeledEntry(body, field.label, show="•" if field.kind == "password" else None)
            widget.grid(row=row, column=0, sticky="ew")
            widget.on_enter(self._enter_pressed)
            self._inputs[field.name] = widget

        self._message = MessageArea(self, on_busy=self._busy)
        self._message.pack(fill="x", pady=(0, 10))

        self._buttons = Frame(self, bg=COLORS["white"])
        self._buttons.pack(fill="x", side="bottom")
        self._add_button = HoverButton(self._buttons, f"Add {noun}", self._add)
        self._edit_button = HoverButton(self._buttons, f"Edit {noun}", self._start_edit)
        self._delete_button = danger_button(self._buttons, f"Delete {noun}", self._delete)
        self._save_button = HoverButton(self._buttons, "Save changes", self._save)
        self._cancel_button = plain_button(self._buttons, "Cancel", self._cancel)
        self.show_empty()

    # ------------------------------------------------------------------ for the page
    @property
    def record_id(self):
        return self._record_id

    def values(self):
        """What is typed in: text for entries, the chosen VALUE for drop-downs (None if nothing chosen)."""
        return {name: widget.get() for name, widget in self._inputs.items()}

    def set_options(self, name, options):
        widget = self._inputs[name]
        current = widget.get()
        widget.set_options(options)
        widget.set(current)

    def show_empty(self):
        """Nothing selected: empty inputs, ready to add a new record."""
        self._record_id, self._saved = None, {}
        self._message.hide()
        for widget in self._inputs.values():
            widget.clear()
        self._set_mode(ADD)

    def show_record(self, record_id, values):
        """A row was selected: show its details, read-only."""
        self._record_id, self._saved = record_id, dict(values)
        self._message.hide()
        for name, widget in self._inputs.items():
            widget.set(values.get(name, ""))
        self._set_mode(VIEW)

    def focus_first(self):
        next(iter(self._inputs.values())).focus_entry()

    # ------------------------------------------------------------------ modes
    def _set_mode(self, mode):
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
        shown = {ADD: [self._add_button], VIEW: [self._edit_button, self._delete_button],
                 EDIT: [self._save_button, self._cancel_button]}[mode]
        for index, button in enumerate(shown):
            button.pack(side="left", fill="x", expand=True, padx=(0 if index == 0 else 10, 0))

    def _busy(self, open_):
        """While a message is showing, hide the normal buttons so there is one clear choice."""
        if open_:
            self._buttons.pack_forget()
        else:
            self._buttons.pack(fill="x", side="bottom")

    # ------------------------------------------------------------------ actions
    def _enter_pressed(self):
        if self._message.is_open:
            return
        if self._mode == ADD:
            self._add()
        elif self._mode == EDIT:
            self._save()

    def _add(self):
        try:
            self._on_add(self.values())
        except ValueError as error:
            self._message.show(str(error), error=True)
            return
        self.show_empty()
        self._message.show(f"The {self._noun} was added.")

    def _start_edit(self):
        self._set_mode(EDIT)
        self.focus_first()

    def _save(self):
        values = self.values()
        self._message.ask(f"Save changes to {self._record_name(values)}?", on_yes=lambda: self._do_save(values),
                          yes="Save", no="Cancel")

    def _do_save(self, values):
        try:
            self._on_save(self._record_id, values)  # the page reloads and calls show_record() again
        except ValueError as error:
            self._message.show(str(error), error=True)
            return
        self._message.show("Changes saved.")

    def _cancel(self):
        for name, widget in self._inputs.items():
            widget.set(self._saved.get(name, ""))
        self._set_mode(VIEW)

    def _delete(self):
        record_id = self._record_id
        self._message.ask(f"Delete {self._record_name(self._saved)}? This cannot be undone.",
                          on_yes=lambda: self._do_delete(record_id), yes="Delete", no="Keep")

    def _do_delete(self, record_id):
        try:
            self._on_delete(record_id)  # the page reloads and calls show_empty()
        except ValueError as error:
            self._message.show(str(error), error=True)
            return
        self._message.show(f"The {self._noun} was deleted.")
