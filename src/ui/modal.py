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
    modal.add(self, "Add Student", model, command=service.create)
    modal.edit(self, "Edit Student", model, values=row_dict,
               command=lambda data: service.update(student_id, data))

`command` for add/edit receives ONE dict: {field.name: value}.
Dropdown values are the *value* of the selected option (not the label).
If `command` raises an exception, the modal stays open and shows the error.
"""
from dataclasses import dataclass, field as dc_field
from tkinter import Toplevel, Frame, Label, Entry, StringVar
from tkinter import ttk

# ---- adjust these two imports to match your project ----
from ui.hover_button import HoverButton     # noqa
from config import COLORS               # noqa
# --------------------------------------------------------


@dataclass
class Field:
    name: str                       # key in the returned dict
    label: str                      # text shown above the input
    type: str = "entry"             # "entry" | "password" | "dropdown"
    options: list = dc_field(default_factory=list)
    # options: ["A", "B"]  or  [("Label A", 1), ("Label B", 2)]
    default: object = ""
    required: bool = True


class _Modal:
    def __init__(self, parent_root, title="Modal"):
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
        """Run a service callback. Close on success, show the error on failure."""
        try:
            if fn:
                fn(*args)
        except Exception as e:
            self._show_error(str(e))
            return False
        self.close()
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
        self.model = model
        self.command = command
        self.vars = {}          # field.name -> StringVar
        self.lookup = {}        # field.name -> {label: value} for dropdowns
        values = values or {}

        form = Frame(self.body, bg="white")
        form.pack(fill="x", padx=30)

        for f in model:
            Label(form, text=f.label + (" *" if f.required else ""),
                  bg="white", fg="black", anchor="w").pack(fill="x", pady=(8, 0))
            var = StringVar()
            self.vars[f.name] = var
            current = values.get(f.name, f.default)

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
                Entry(form, textvariable=var, bd=1, relief="solid",
                      show="*" if f.type == "password" else "").pack(fill="x", ipady=3)

        HoverButton(self.footer, text=submit_text, bg="white",
                    hover_bg=COLORS["primary"], fg="black",
                    command=self.submit).pack(side="right", padx=30)
        HoverButton(self.footer, text="Cancel", bg="white", hover_bg="red",
                    fg="black", command=self.close).pack(side="left", padx=30)

        self.win.bind("<Return>", lambda e: self.submit())
        self._fit()

    def collect(self):
        data = {}
        for f in self.model:
            raw = self.vars[f.name].get().strip()
            if f.required and not raw:
                raise ValueError(f"{f.label} is required.")
            if f.type == "dropdown":
                data[f.name] = self.lookup[f.name].get(raw)   # selected VALUE
            else:
                data[f.name] = raw
        return data

    def submit(self):
        try:
            data = self.collect()
        except ValueError as e:
            self._show_error(str(e))
            return
        self._run(self.command, data)


# ---------------- public API ----------------

def message(parent, message, title="Message"):
    return _MessageModal(parent, message, title)


def delete(parent, message="Are you sure you want to delete this?",
           command=None, title="DELETE"):
    return _DeleteModal(parent, message, title, command)


def add(parent, title, model, command):
    return _FormModal(parent, title, model, command, "Create")


def edit(parent, title, model, values, command):
    return _FormModal(parent, title, model, command, "Save", values=values)