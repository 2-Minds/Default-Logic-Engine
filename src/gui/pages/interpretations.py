"""04 · Interpretations"""
import tkinter as tk
from tkinter import simpledialog, messagebox

from src.gui import theme as T
from src.gui.controller import domain_status
from src.gui.formatting import subscript
from src.gui.pages.base import Page
from src.gui.widgets import Btn, Card, CodeEditor, Dropdown, Field, lbl, sep


class InterpretationsPage(Page):
    key = "interpretations"
    nav_number = "04"
    nav_label = "Interpretations"

    def __init__(self, app):
        super().__init__(app)
        self.name = None
        self.selected = {"predicates": None, "functions": None}
        self.edits = {}
        self.results = {}
        self._theory_id = None

    def show(self, keep_scroll=False):
        theory = self.ws.current
        if theory is not None and theory.id != self._theory_id:
            self._theory_id, self.name, self.edits, self.results = theory.id, None, {}, {}
            self.selected = {"predicates": None, "functions": None}
        super().show(keep_scroll)

    def _label(self, names, name):
        return f"I{subscript(names.index(name) + 1)} · {name}"

    # ---------------------------------------------------------------- build
    def build(self, parent):
        theory = self.ws.current
        names = self.ws.interpretation_names(theory)
        if self.name not in names:
            self.name = names[0] if names else None
        actions = ([("Check against theory", self.check_against_theory, "secondary"), ("Save interpretation", self.save, "primary"),] if self.name else [])
        self.header(parent, "Define what symbols mean", "Interpretations",
                    "Set the domain, map constants, and interpret detected predicates and functions in Python.",
                    actions)
        self._selector(parent, theory, names)
        if self.name is None:
            card = Card(parent, padx=32, pady=28)
            card.pack(fill="x", pady=(22, 0))
            lbl(card.body, "No interpretation yet", "h2").pack(anchor="w")
            lbl(card.body, "An interpretation gives every predicate, function and constant of the theory a meaning "
                           "over a domain. Create one to start.", "body", T.MUTED, wrap=True).pack(fill="x", pady=(6, 16))
            Btn(card.body, "+ New interpretation", self.new).pack(anchor="w")
            return
        predicates, constants, functions = self.ws.symbols(theory)
        self._detected(parent, predicates, constants, functions)
        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x", pady=(22, 0))
        columns.grid_columnconfigure(0, weight=2, uniform="i")
        columns.grid_columnconfigure(1, weight=5, uniform="i")
        self._universe(columns, constants).grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = tk.Frame(columns, bg=T.BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        self._symbols(right, "Predicate interpretations", "predicates", predicates, True)
        self._symbols(right, "Function interpretations", "functions", functions, False)

    def _selector(self, parent, theory, names):
        card = Card(parent, padx=28, pady=20)
        card.pack(fill="x")
        row = tk.Frame(card.body, bg=T.WHITE)
        row.pack(fill="x")
        row.grid_columnconfigure(1, weight=1)
        left = tk.Frame(row, bg=T.WHITE)
        left.grid(row=0, column=0, sticky="w", padx=(0, 60))
        lbl(left, "THEORY", "eyebrow", T.MUTED).pack(anchor="w")
        lbl(left, f"{theory.name} · v{self.ws.version_number(theory)}", "h3").pack(anchor="w", pady=(10, 0))
        mid = tk.Frame(row, bg=T.WHITE)
        mid.grid(row=0, column=1, sticky="ew")
        lbl(mid, "NAMED INTERPRETATION", "eyebrow", T.MUTED).pack(anchor="w")
        line = tk.Frame(mid, bg=T.WHITE)
        line.pack(fill="x", pady=(8, 0))
        if names:
            labels = [self._label(names, n) for n in names]
            Dropdown(line, labels, self._label(names, self.name), lambda v: self._pick(names, labels, v),
                     min_chars=22).pack(side="left")
            for n in names:
                if n != self.name:
                    Btn(line, self._label(names, n), lambda n=n: self._set_name(n), "secondary", padx=14, pady=8,
                        font="small_bold").pack(side="left", padx=(10, 0))
        Btn(line, "+ New", self.new, "secondary", padx=22, pady=8, font="small_bold").pack(side="left", padx=(10, 0))
        if names:
            Btn(line, "Delete", self.delete, "plain", padx=14, pady=8, font="small").pack(side="left", padx=(10, 0))

    def _detected(self, parent, predicates, constants, functions):
        box = tk.Frame(parent, bg=T.BLUE_SOFT)
        box.pack(fill="x", pady=(22, 0))
        inner = tk.Frame(box, bg=T.BLUE_SOFT)
        inner.pack(fill="x", padx=24, pady=18)
        inner.grid_columnconfigure(0, weight=1)
        left = tk.Frame(inner, bg=T.BLUE_SOFT)
        left.grid(row=0, column=0, sticky="ew")
        lbl(left, "SYMBOLS DETECTED IN THEORY", "eyebrow", T.BLUE, bg=T.BLUE_SOFT).pack(anchor="w")
        lbl(left, "Names and arities are read-only and stay in sync with the theory.", "small", T.MUTED,
            bg=T.BLUE_SOFT).pack(anchor="w", pady=(6, 8))
        lbl(left, "Predicates: " + (" · ".join(f"{n}/{a}" for n, a in predicates) or "none"), "mono", T.INK,
            bg=T.BLUE_SOFT, wrap=True).pack(fill="x")
        right = tk.Frame(inner, bg=T.BLUE_SOFT)
        right.grid(row=0, column=1, sticky="ne", padx=(30, 0))
        lbl(right, "Constants: " + (", ".join(constants) or "none"), "mono", T.INK, bg=T.BLUE_SOFT).pack(anchor="w", pady=(18, 4))
        lbl(right, "Functions: " + (", ".join(f"{n}/{a}" for n, a in functions) or "none"), "mono",
            T.INK if functions else T.FAINT, bg=T.BLUE_SOFT).pack(anchor="w")

    def _universe(self, parent, constants):
        draft = self.ws.interpretation(self.name)
        card = Card(parent, padx=22, pady=22)
        lbl(card.body, "Universe & constants", "h2").pack(anchor="w", pady=(0, 16))
        lbl(card.body, "DOMAIN", "eyebrow", T.MUTED).pack(anchor="w", pady=(0, 8))
        self.domain_field = Field(card.body, "a, b, c", on_change=self._domain_typed, on_submit=self.apply_domain)
        self.domain_field.pack(fill="x")
        lbl(card.body, "Comma-separated domain elements.", "small", T.MUTED).pack(anchor="w", pady=(6, 10))
        Btn(card.body, "Apply domain", self.apply_domain, "secondary", pady=10).pack(fill="x")
        self.domain_msg = lbl(card.body, "", "small", T.GREEN)
        self.domain_msg.pack(anchor="w", pady=(8, 0))
        self.domain_field.set(draft["domain"])
        sep(card.body).pack(fill="x", pady=18)
        lbl(card.body, "CONSTANT MAPPINGS", "eyebrow", T.MUTED).pack(anchor="w")
        lbl(card.body, "Detected from theory", "small", T.MUTED).pack(anchor="w", pady=(6, 10))
        elements = [e.strip() for e in draft["domain"].split(",") if e.strip()]
        if constants:
            head = tk.Frame(card.body, bg=T.WHITE)
            head.pack(fill="x")
            head.grid_columnconfigure((0, 1), weight=1, uniform="k")
            lbl(head, "Constant", "small", T.MUTED).grid(row=0, column=0, sticky="w")
            lbl(head, "Denotes", "small", T.MUTED).grid(row=0, column=1, sticky="w")
            for index, constant in enumerate(constants, 1):
                lbl(head, constant, "mono").grid(row=index, column=0, sticky="w", pady=8)
                Dropdown(head, elements, draft["constants"].get(constant, ""), kind="field", font="mono",
                         min_chars=8, command=lambda v, c=constant: self.ws.set_constant(self.name, c, v)
                         ).grid(row=index, column=1, sticky="ew", pady=6)
        note = tk.Frame(card.body, bg=T.ROW)
        note.pack(fill="x", pady=(14, 0))
        lbl(note, "Choose a domain element for each detected constant. "
                  + ("" if constants else "No symbols to add."), "small", T.MUTED, bg=T.ROW,
            wrap=True).pack(fill="x", padx=14, pady=12)
        return card

    def _symbols(self, parent, title, kind, symbols, with_count):
        card = Card(parent, padx=24, pady=22)
        card.pack(fill="x", pady=(0, 22))
        head = tk.Frame(card.body, bg=T.WHITE)
        head.pack(fill="x")
        lbl(head, title, "h2").pack(side="left")
        if with_count:
            defined, total = self.ws.defined_counts(self.name)
            lbl(head, f"{defined} of {total} defined", "small", T.GREEN if defined == total else T.AMBER).pack(side="right", pady=(6, 0))
        else:
            lbl(head, f"Python 3 · {len(symbols)} detected", "small", T.MUTED).pack(side="right", pady=(6, 0))
        if not symbols:
            lbl(card.body, "No function symbols in this theory", "bold").pack(anchor="w", pady=(14, 6))
            lbl(card.body, "Detected functions get a Python editor with their signature filled in.", "small", T.MUTED).pack(anchor="w")
            lbl(card.body, "Return one domain element for every input tuple. Names and arities stay fixed.", "small", T.MUTED).pack(anchor="w", pady=(4, 0))
            return
        keys = [f"{n}/{a}" for n, a in symbols]
        if self.selected[kind] not in keys:
            self.selected[kind] = keys[0]
        tabs = tk.Frame(card.body, bg=T.WHITE)
        tabs.pack(fill="x", pady=(16, 14))
        for key in keys:
            active = key == self.selected[kind]
            Btn(tabs, key, lambda k=key: self._tab(kind, k), "primary" if active else "secondary", padx=16, pady=8,
                font="small_bold").pack(side="left", padx=(0, 8))
        symbol, arity = symbols[keys.index(self.selected[kind])]
        source, saved = self.ws.symbol_source(self.name, kind, symbol, arity)
        source = self.edits.get((self.name, kind, symbol), source)
        meta = tk.Frame(card.body, bg=T.WHITE)
        meta.pack(fill="x", pady=(0, 8))
        lbl(meta, "Python 3", "small", T.MUTED).pack(side="left")
        lbl(meta, "Signature from theory · return " + ("True or False" if kind == "predicates" else "a domain element"),
            "small", T.MUTED).pack(side="right")
        editor = CodeEditor(card.body, height=7)
        editor.pack(fill="x")
        editor.set(source)
        editor.on_change(lambda: self.edits.__setitem__((self.name, kind, symbol), editor.get()))
        foot = tk.Frame(card.body, bg=T.WHITE)
        foot.pack(fill="x", pady=(14, 0))

        Btn(
            foot, "Save " + ("predicate" if kind == "predicates" else "function"),
            lambda: self._run(editor, kind, symbol, arity, True),
            "primary", pady=10,
        ).pack(side="right")

        Btn(
            foot, "Test " + ("predicate" if kind == "predicates" else "function"),
            lambda: self._run(editor, kind, symbol, arity, False),
            "secondary", pady=10,
        ).pack(side="right", padx=(0, 10))
    # ---------------------------------------------------------- behaviour
    def _domain_typed(self):
        ok, message = domain_status(self.domain_field.get())
        self.domain_field.set_error(not ok and bool(self.domain_field.get().strip()))
        self.domain_msg.configure(text=message, fg=T.GREEN if ok else T.RED)

    def _pick(self, names, labels, value):
        self._set_name(names[labels.index(value)])

    def _set_name(self, name):
        self.name = name
        self.render()

    def _tab(self, kind, key):
        self.selected[kind] = key
        self.render()

    def new(self):
        name = simpledialog.askstring("New interpretation", "Name of the interpretation:", parent=self.app)
        if name is None:
            return
        ok, created = self.app.guard(self.ws.new_interpretation, name)
        if ok:
            self.name = created
            self.render()

    def delete(self):
        if self.name and self.app.confirm("Delete interpretation", f"Delete “{self.name}”?"):
            ok, _ = self.app.guard(self.ws.remove_interpretation, self.name)
            if ok:
                self.name = None
                self.app.data_changed(rebuild=True)

    def apply_domain(self):
        ok, _ = self.app.guard(self.ws.apply_interpretation_domain, self.name, self.domain_field.get())
        if ok:
            self.render()

    def _run(self, editor, kind, symbol, arity, save):
        source = editor.get()
        action = self.ws.save_symbol if save else self.ws.test_symbol

        try:
            results = action(self.name, kind, symbol, arity, source)
        except ValueError as error:
            messagebox.showerror(
                "Interpretation error",
                str(error),
                parent=self.app,
            )
            self.edits[(self.name, kind, symbol)] = source
            return

        self.edits[(self.name, kind, symbol)] = source

        if save:
            self.app.data_changed(rebuild=True)
            messagebox.showinfo(
                "Saved",
                f"{symbol}/{arity} saved in interpretation “{self.name}”.",
                parent=self.app,
            )
        else:
            text = "\n".join(f"{call} → {value}" for call, value in results)
            messagebox.showinfo(
                "Test results",
                text or "No test cases (the domain is empty).",
                parent=self.app,
            )

    def save(self):
        ok, _ = self.app.guard(self.ws.save_interpretation, self.name)
        if ok:
            self.app.data_changed(rebuild=True)
            self.app.toast(f"Interpretation “{self.name}” saved", "green")

    def check_against_theory(self):
        ok, _ = self.app.guard(self.ws.save_interpretation, self.name)
        if not ok:
            return
        ok, results = self.app.guard(self.ws.check_interpretation_against_theory,self.name,)
        if not ok:
            return

        if not results:
            messagebox.showinfo(
                "Interpretation check",
                "No facts in the theory to check.",
                parent=self.app,
            )
            return

        lines = [
            f"{'TRUE' if value is True else 'FALSE' if value is False else 'UNKNOWN'}  {formula}"
            for formula, value in results
        ]
        satisfies_theory = all(value is True for _, value in results)
        summary = (
            "This interpretation satisfies all theory facts."
            if satisfies_theory
            else "This interpretation is NOT a model of the theory facts."
        )

        messagebox.showinfo(
            "Interpretation check",
            summary + "\n\n" + "\n".join(lines),
            parent=self.app,
        )