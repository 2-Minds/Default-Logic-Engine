"""Facts (W) and Default rules (D) panels, shared by the workspace and the validator."""
import tkinter as tk

from src.gui import theme as T
from src.gui.formatting import fmt_default, fmt_formula, plural
from src.gui.widgets import Btn, Card, Field, Link, lbl


class TheoryAdapter:
    """Edits the saved theory that is currently open."""

    def __init__(self, ws):
        self.ws = ws

    def facts(self):
        return [(r.label, r.text, "", r.formula) for r in self.ws.facts()]

    def defaults(self):
        return [(r.label, r.text, r.note, r.rule) for r in self.ws.defaults()]

    check_fact = lambda self, text: self.ws.check_fact(text)
    check_default = lambda self, text: self.ws.check_default(text)
    add_fact = lambda self, text: self.ws.add_fact(text)
    add_default = lambda self, text: self.ws.add_default(text)
    remove_fact = lambda self, token: self.ws.remove_fact(token)
    remove_default = lambda self, token: self.ws.remove_default(token)
    edit_fact = lambda self, token, text: self.ws.edit_fact(token, text)
    edit_default = lambda self, token, text: self.ws.edit_default(token, text)


class ScratchAdapter:
    """Edits the throw-away theory of the Extension validator (never touches saved theories)."""

    def __init__(self, ws):
        self.ws = ws

    def facts(self):
        return [(f"w{i}", fmt_formula(f), "", i - 1) for i, f in enumerate(self.ws.scratch.facts, 1)]

    def defaults(self):
        return [(f"d{i}", fmt_default(d), "", i - 1) for i, d in enumerate(self.ws.scratch.defaults, 1)]

    def check_fact(self, text):
        from src.gui.controller import parse_formula
        parse_formula(text, self.ws.scratch_domain())

    def check_default(self, text):
        from src.gui.controller import parse_default
        parse_default(text, self.ws.scratch_domain())

    add_fact = lambda self, text: self.ws.scratch_add_fact(text)
    add_default = lambda self, text: self.ws.scratch_add_default(text)
    remove_fact = lambda self, token: self.ws.scratch_remove_fact(token)
    remove_default = lambda self, token: self.ws.scratch_remove_default(token)
    edit_fact = lambda self, token, text: self.ws.scratch_edit_fact(token, text)
    edit_default = lambda self, token, text: self.ws.scratch_edit_default(token, text)


class RulePanel(Card):
    """Common behaviour: rows with Edit/Remove, inline editing, an 'add' field with live checking."""
    kind = "fact"
    title = ""
    subtitle = ""
    add_title = ""
    placeholder = ""
    hint = ""
    add_label = ""
    unit = ("fact", "facts")

    def __init__(self, parent, app, adapter, on_change, compact=False):
        super().__init__(parent, padx=22 if compact else 24, pady=20)
        self.app, self.adapter, self.on_change, self.compact = app, adapter, on_change, compact
        self.editing = None
        self.draft = ""
        self.render()

    # ---- adapter dispatch
    def items(self):
        return self.adapter.facts() if self.kind == "fact" else self.adapter.defaults()

    def check(self, text):
        (self.adapter.check_fact if self.kind == "fact" else self.adapter.check_default)(text)

    def add(self, text):
        (self.adapter.add_fact if self.kind == "fact" else self.adapter.add_default)(text)

    def remove(self, token):
        (self.adapter.remove_fact if self.kind == "fact" else self.adapter.remove_default)(token)

    def edit(self, token, text):
        (self.adapter.edit_fact if self.kind == "fact" else self.adapter.edit_default)(token, text)

    # ---- drawing
    def render(self):
        for child in self.body.winfo_children():
            child.destroy()
        items = self.items()
        head = tk.Frame(self.body, bg=T.WHITE)
        head.pack(fill="x")
        lbl(head, self.title, "h3" if self.compact else "h2").pack(side="left")
        lbl(head, plural(len(items), *self.unit), "small", T.MUTED).pack(side="right", pady=(6, 0))
        if self.subtitle:
            lbl(self.body, self.subtitle, "small", T.MUTED, wrap=True).pack(fill="x", pady=(4, 12))
        else:
            tk.Frame(self.body, height=10, bg=T.WHITE).pack()
        if not items:
            lbl(self.body, f"No {self.unit[1]} yet.", "small", T.FAINT).pack(anchor="w", pady=(2, 10))
        for label, text, note, token in items:
            if self.editing == token and self.editing is not None:
                self._edit_row(label, text, token)
            else:
                self._row(label, text, note, token)

        lbl(self.body, self.add_title, "bold" if not self.compact else "small_bold").pack(anchor="w", pady=(18, 8))
        self.field = Field(self.body, self.placeholder, on_change=self._typed, on_submit=self._submit)
        self.field.pack(fill="x")
        self.error = lbl(self.body, "", "small", T.RED, wrap=True)
        self.error.pack(fill="x", pady=(6, 0))
        foot = tk.Frame(self.body, bg=T.WHITE)
        foot.pack(fill="x", pady=(8, 0))
        self.button = Btn(foot, self.add_label, self._submit, "secondary", padx=18, pady=8)
        self.button.pack(side="right")
        lbl(foot, self.hint, "small", T.FAINT, wrap=True).pack(side="left", fill="x", expand=True, padx=(0, 12))
        if self.draft:
            self.field.set(self.draft)   # triggers _typed once every widget exists
        else:
            self._typed()

    def _row(self, label, text, note, token):
        row = tk.Frame(self.body, bg=T.ROW)
        row.pack(fill="x", pady=3)
        top = tk.Frame(row, bg=T.ROW)
        top.pack(fill="x", padx=14, pady=(10, 0 if self.kind == "default" else 10))
        lbl(top, label, "mono_small", T.FAINT, bg=T.ROW).pack(side="left", padx=(0, 14))
        if self.kind == "fact":
            lbl(top, text, "mono", T.INK, bg=T.ROW).pack(side="left")
        else:
            lbl(top, note or "", "small_bold", T.INK, bg=T.ROW).pack(side="left")
        Link(top, "Remove", lambda t=token: self._remove(t), fg=T.MUTED, font="small", bg=T.ROW).pack(side="right")
        Link(top, "Edit", lambda t=token: self._begin_edit(t), font="small", bg=T.ROW).pack(side="right", padx=(0, 14))
        if self.kind == "default":
            lbl(row, text, "mono_small", T.MUTED, bg=T.ROW, wrap=True).pack(fill="x", padx=14, pady=(4, 10))

    def _edit_row(self, label, text, token):
        row = tk.Frame(self.body, bg=T.BLUE_SOFT, highlightthickness=1, highlightbackground=T.BLUE_BORDER)
        row.pack(fill="x", pady=3)
        inner = tk.Frame(row, bg=T.BLUE_SOFT)
        inner.pack(fill="x", padx=12, pady=10)
        lbl(inner, f"Editing {label}", "small_bold", T.BLUE, bg=T.BLUE_SOFT).pack(anchor="w", pady=(0, 6))
        field = Field(inner, "", on_submit=lambda: self._save_edit(token, field, message))
        field.pack(fill="x")
        field.set(text)
        message = lbl(inner, "", "small", T.RED, bg=T.BLUE_SOFT, wrap=True)
        message.pack(fill="x", pady=(6, 0))
        buttons = tk.Frame(inner, bg=T.BLUE_SOFT)
        buttons.pack(fill="x", pady=(8, 0))
        Btn(buttons, "Save", lambda: self._save_edit(token, field, message), "primary", padx=16, pady=6).pack(side="left")
        Btn(buttons, "Cancel", self._cancel_edit, "secondary", padx=16, pady=6).pack(side="left", padx=(8, 0))
        field.focus()

    # ---- behaviour
    def _typed(self):
        text = self.field.get().strip()
        self.draft = self.field.get()
        if not text:
            self.field.set_error(False)
            self.error.configure(text="")
            self.button.set_enabled(False)
            return
        try:
            self.check(text)
        except ValueError as error:
            self.field.set_error(True)
            self.error.configure(text=str(error))
            self.button.set_enabled(False)
        except Exception as error:
            self.field.set_error(True)
            self.error.configure(text=f"{type(error).__name__}: {error}")
            self.button.set_enabled(False)
        else:
            self.field.set_error(False)
            self.error.configure(text="")
            self.button.set_enabled(True)

    def _submit(self):
        text = self.field.get().strip()
        if not text or not self.button.enabled:
            return
        ok, _ = self.app.guard(self.add, text)
        if ok:
            self.draft = ""
            self.on_change()

    def _remove(self, token):
        ok, _ = self.app.guard(self.remove, token)
        if ok:
            self.editing = None
            self.on_change()

    def _begin_edit(self, token):
        self.editing = token
        self.render()

    def _cancel_edit(self):
        self.editing = None
        self.render()

    def _save_edit(self, token, field, message):
        try:
            self.edit(token, field.get().strip())
        except ValueError as error:
            field.set_error(True)
            message.configure(text=str(error))
            return
        self.editing = None
        self.on_change()


class FactsPanel(RulePanel):
    kind = "fact"
    title = "Facts (W)"
    subtitle = "Statements accepted as true."
    add_title = "Add a fact"
    placeholder = "Enter a fact"
    hint = "Use predicates, constants, and logical operators."
    add_label = "Add fact"
    unit = ("fact", "facts")


class DefaultsPanel(RulePanel):
    kind = "default"
    title = "Default rules (D)"
    subtitle = "Defeasible rules, applied when consistent."
    add_title = "Add a default rule"
    placeholder = "Prerequisite : justification / conclusion"
    hint = "Variables are grounded over the current domain."
    add_label = "Add rule"
    unit = ("rule", "rules")
