"""
Reusable modals.

    import modal
    from modal import Field

    modal.message(self, "Saved!")
    modal.delete(self, "Delete this student?", command=lambda: service.delete(student_id))

    model = [
        Field("name", "Name"),
        Field("email", "Email"),
        Field("course_id", "Course", type="dropdown",
              options=[("BSIT", 1), ("BSCS", 2)]),   # (label shown, value returned)
    ]
    def on_create(result):            # result is the SAME model, with values filled in
        student_service.create(result.name, result.email, result.course_id)

    modal.add(self, "Add Student", model, command=on_create)
    modal.edit(self, "Edit Student", model, values=row_dict,
               command=lambda result: student_service.update(student_id, result))

`command` for add/edit receives the model back (a `Model`, same Fields) with
`.value` set on every field. Use result.name, result["name"].value, or
result.to_dict(). Dropdown values are the *value* of the selected option.
If `command` raises an exception, the modal stays open and shows the error.
"""
import copy as _copy
import dataclasses
import traceback
from dataclasses import dataclass, field as dc_field
from tkinter import Toplevel, Frame, Label, Entry, StringVar
from tkinter import ttk

# ---- adjust these two imports to match your project ----
from ui.hover_button import HoverButton      # noqa
from config import COLORS               # noqa
# --------------------------------------------------------


@dataclass
class Field:
    name: str                       # attribute / key name
    label: str                      # text shown above the input
    type: str = "entry"             # "entry" | "password" | "dropdown"
    options: list = dc_field(default_factory=list)
    # options: ["A", "B"]  or  [("Label A", 1), ("Label B", 2)]
    default: object = ""
    required: bool = True
    value: object = None            # pre-fill (edit) / filled-in result (add & edit)
    cast: object = None             # e.g. int / float, applied to the typed text


class Model(list):
    """A list of Fields. Pass it in, and the same shape comes back with `.value` filled.

        result.name            -> value of the "name" field
        result["name"]         -> the Field object
        result.to_dict()       -> {"name": ..., "course_id": ...}
    """

    def __init__(self, fields=()):
        super().__init__(fields)

    def __getitem__(self, key):
        if isinstance(key, str):
            for f in self:
                if f.name == key:
                    return f
            raise KeyError(key)
        return super().__getitem__(key)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        for f in self:
            if f.name == name:
                return f.value
        raise AttributeError(name)

    def fill(self, values):
        """Set field values from a dict (e.g. a database row)."""
        for f in self:
            if f.name in values:
                f.value = values[f.name]
        return self

    def to_dict(self):
        return {f.name: f.value for f in self}

    def copy(self):
        return Model(_copy.copy(f) for f in self)


_CASTS = {int: int, float: float, "int": int, "float": float}


def model_from_class(cls):
    """Build a Model from a dataclass or pydantic (v2) class.

    Per-field options go in the field's metadata (dataclass) or
    json_schema_extra (pydantic):
        label, type ("entry" | "password" | "dropdown"), options, required, skip
    e.g.  role: str = field(metadata={"type": "dropdown",
                                      "options": [("Admin", "admin"), ("Staff", "staff")]})
          id: int = field(default=0, metadata={"skip": True})   # no input made
    """
    items = []   # (name, annotation, default, required, meta)
    if dataclasses.is_dataclass(cls):
        for f in dataclasses.fields(cls):
            has_default = (f.default is not dataclasses.MISSING
                           or f.default_factory is not dataclasses.MISSING)
            default = f.default if f.default is not dataclasses.MISSING else ""
            items.append((f.name, f.type, default, not has_default, dict(f.metadata)))
    elif hasattr(cls, "model_fields"):
        for name, info in cls.model_fields.items():
            extra = info.json_schema_extra if isinstance(info.json_schema_extra, dict) else {}
            required = info.is_required()
            items.append((name, info.annotation, "" if required else info.default,
                          required, dict(extra)))
    else:
        raise TypeError(f"{cls!r} must be a dataclass or pydantic model, or pass a list of Field.")

    fields = []
    for name, ann, default, required, meta in items:
        if meta.get("skip"):
            continue
        fields.append(Field(
            name=name,
            label=meta.get("label", name.replace("_", " ").title()),
            type=meta.get("type", "entry"),
            options=meta.get("options", []),
            default=default if default is not None else "",
            required=meta.get("required", required),
            cast=_CASTS.get(ann),
        ))
    return Model(fields)


def _read_response(resp):
    """Understand a ServiceResponse-like object. Returns (ok, message).
    Adjust the attribute names below if yours differ."""
    if resp is None:
        return True, None
    ok = True
    for attr in ("success", "ok", "is_ok", "is_success"):
        if hasattr(resp, attr):
            v = getattr(resp, attr)
            ok = bool(v() if callable(v) else v)
            break
    msg = None
    for attr in ("message", "msg"):
        if hasattr(resp, attr):
            msg = getattr(resp, attr)
            break
    return ok, msg


class _Modal:
    def __init__(self, parent_root, title="Modal"):
        self.parent_root = parent_root
        self.notify = True          # show a message modal after a successful action
        self.parent = parent_root.app.root
        self.parent.update_idletasks()
        self._px, self._py = self.parent.winfo_rootx(), self.parent.winfo_rooty()
        self._pw, self._ph = self.parent.winfo_width(), self.parent.winfo_height()

        # Overlay (translucent)
        self.overlay = Toplevel(self.parent)
        self.overlay.overrideredirect(True)
        self.overlay.configure(bg="black")
        self.overlay.geometry(f"{self._pw}x{self._ph}+{self._px}+{self._py}")
        self.overlay.update_idletasks()
        self.overlay.attributes("-alpha", 0.35)

        # Modal window (opaque), child of overlay so the overlay's grab covers it
        self.win = Toplevel(self.overlay)
        self.win.overrideredirect(True)
        self.win.configure(bg="white")

        self.body = Frame(self.win, bg="white")
        self.body.pack(side="top", fill="both", expand=True)
        self.footer = Frame(self.win, bg="white", pady=20, padx=10)
        self.footer.pack(side="bottom", fill="x")

        Label(self.body, text=title, bg="white", fg="black",
              font=("Arial", 14, "bold")).pack(pady=(20, 10))

        self.overlay.wait_visibility()
        self.overlay.grab_set()
        self.win.lift()
        self.win.focus_force()
        self.win.bind("<Escape>", lambda e: self.close())

    def _fit(self, width=400):
        """Size the modal to its content and center it over the parent."""
        self.win.update_idletasks()
        height = self.win.winfo_reqheight()
        x = self._px + (self._pw - width) // 2
        y = self._py + (self._ph - height) // 2
        self.win.geometry(f"{width}x{height}+{x}+{y}")

    def _run(self, fn, *args):
        """Run a service callback.
        - returns a ServiceResponse: fail -> stay open and show its message
        - raises: stay open and show the error
        - success -> close (and show the success message if self.notify)"""
        try:
            resp = fn(*args) if fn else None
        except Exception as e:
            traceback.print_exc()       # remove once everything works
            self._show_error(str(e))
            return False
        ok, msg = _read_response(resp)
        if not ok:
            self._show_error(msg or "Something went wrong.")
            return False
        self.close()
        if self.notify and msg:
            _MessageModal(self.parent_root, msg)
        return True

    def _show_error(self, text):
        if not hasattr(self, "_error"):
            self._error = Label(self.body, text="", bg="white", fg="red",
                                wraplength=340, justify="left")
            self._error.pack(pady=(5, 0))
        self._error.config(text=text)
        self._fit(self.win.winfo_width())

    def close(self):
        self.overlay.grab_release()
        self.overlay.destroy()  # also destroys self.win


class _MessageModal(_Modal):
    def __init__(self, parent, message, title="Message"):
        super().__init__(parent, title)
        Label(self.body, text=message, bg="white", fg="black",
              wraplength=340).pack(padx=20)
        HoverButton(self.footer, text="Okay", bg="white",
                    hover_bg=COLORS["primary"], fg="black",
                    command=self.close).pack(anchor="center")
        self._fit()


class _DeleteModal(_Modal):
    def __init__(self, parent, message="Are you sure?", title="DELETE", command=None):
        super().__init__(parent, title)
        Label(self.body, text=message, bg="white", fg="black",
              wraplength=340).pack(padx=20)
        HoverButton(self.footer, text="Delete", bg="white", hover_bg="red",
                    fg="black",
                    command=lambda: self._run(command)).pack(side="right", padx=30)
        HoverButton(self.footer, text="Cancel", bg="white",
                    hover_bg=COLORS["primary"], fg="black",
                    command=self.close).pack(side="left", padx=30)
        self._fit()


class _FormModal(_Modal):
    """Shared by add and edit. Builds one input per Field in the model."""

    def __init__(self, parent, title, model, command, submit_text, values=None):
        super().__init__(parent, title)
        # `model` may be a list of Field, a Model, or a class (dataclass / pydantic)
        self.model_cls = None
        if isinstance(model, type):
            self.model_cls = model
            model = model_from_class(model)
        if values is not None and not isinstance(values, dict):   # an instance, e.g. a User
            values = (dataclasses.asdict(values) if dataclasses.is_dataclass(values)
                      else values.model_dump() if hasattr(values, "model_dump")
                      else vars(values))
        # Work on a copy so the model you passed in is never mutated / reusable
        self.model = Model(model).copy()
        if values:
            self.model.fill(values)
        model = self.model
        self.command = command
        self.vars = {}          # field.name -> StringVar
        self.lookup = {}        # field.name -> {label: value} for dropdowns

        form = Frame(self.body, bg="white")
        form.pack(fill="x", padx=30)

        for f in model:
            Label(form, text=f.label + (" *" if f.required else ""),
                  bg="white", fg="black", anchor="w").pack(fill="x", pady=(8, 0))
            var = StringVar()
            self.vars[f.name] = var
            current = f.value if f.value is not None else f.default

            if f.type == "dropdown":
                pairs = [o if isinstance(o, tuple) else (str(o), o) for o in f.options]
                self.lookup[f.name] = {label: val for label, val in pairs}
                cb = ttk.Combobox(form, textvariable=var, state="readonly",
                                  values=[label for label, _ in pairs])
                cb.pack(fill="x")
                # `current` is a value (e.g. an id), so find its label
                for label, val in pairs:
                    if val == current or label == current:
                        var.set(label)
                        break
            else:
                var.set("" if current is None else str(current))
                Entry(form, textvariable=var, bd=1, relief="solid",bg='white', fg='black',
                      show="*" if f.type == "password" else "").pack(fill="x", ipady=5, ipadx=5)

        HoverButton(self.footer, text=submit_text, bg="white",
                    hover_bg=COLORS["primary"], fg="black",
                    command=self.submit).pack(side="right", padx=30)
        HoverButton(self.footer, text="Cancel", bg="white", hover_bg="red",
                    fg="black", command=self.close).pack(side="left", padx=30)

        self.win.bind("<Return>", lambda e: self.submit())
        self._fit()

    def collect(self):
        """Return a copy of the model with each field's .value set from the inputs."""
        result = self.model.copy()
        for f in result:
            raw = self.vars[f.name].get().strip()
            if f.required and not raw:
                raise ValueError(f"{f.label} is required.")
            if f.type == "dropdown":
                f.value = self.lookup[f.name].get(raw)   # selected VALUE
            elif f.cast and raw != "":
                try:
                    f.value = f.cast(raw)
                except ValueError:
                    raise ValueError(f"{f.label} is not a valid number.")
            else:
                f.value = raw
        return result

    def submit(self):
        try:
            data = self.collect()
        except ValueError as e:
            self._show_error(str(e))
            return
        if self.model_cls:      # hand back an instance of the class you passed in
            try:
                data = self.model_cls(**data.to_dict())
            except Exception as e:
                traceback.print_exc()   # remove once everything works
                self._show_error(str(e))
                return
        self._run(self.command, data)


# ---------------- public API ----------------

def message(parent, message, title="Message"):
    return _MessageModal(parent, message, title)


def delete(parent, message="Are you sure you want to delete this?",
           command=None, title="DELETE", notify=True):
    m = _DeleteModal(parent, message, title, command)
    m.notify = notify
    return m


def add(parent, title, model, command, notify=True):
    """model: a class (dataclass / pydantic), a Model, or a list of Field.
    With a class, `command` receives an instance of it."""
    m = _FormModal(parent, title, model, command, "Create")
    m.notify = notify
    return m


def edit(parent, title, model, command, values=None, notify=True):
    """values: dict or an instance of the model class. Pre-fills the inputs."""
    m = _FormModal(parent, title, model, command, "Save", values=values)
    m.notify = notify
    return m