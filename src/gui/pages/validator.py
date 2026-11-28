"""05 · Extension validator"""
import tkinter as tk

from src.gui import theme as T
from src.gui.controller import domain_status, parse_formula
from src.gui.formatting import fmt_formula, plural
from src.gui.pages.base import Page
from src.gui.pages.panels import DefaultsPanel, FactsPanel, ScratchAdapter
from src.gui.widgets import Btn, Card, Field, Link, lbl


class ValidatorPage(Page):
    key = "validator"
    nav_number = "05"
    nav_label = "Extension validator"
    needs_theory = False
    crumb_is_theory = False

    def __init__(self, app):
        super().__init__(app)
        self.report = None

    def show(self, keep_scroll=False):
        if not self.ws.scratch.touched and self.ws.current is not None:
            self.ws.scratch_load_active()
        super().show(keep_scroll)

    # ---------------------------------------------------------------- build
    def build(self, parent):
        self.header(parent, "Check your own solution", "Extension validator",
                    "Build your theory, then add formulas and submit one extension at a time.",
                    [("Validate submission", self.validate, "primary")])
        band = tk.Frame(parent, bg=T.BLUE_SOFT)
        band.pack(fill="x")
        inner = tk.Frame(band, bg=T.BLUE_SOFT)
        inner.pack(fill="x", padx=24, pady=14)
        left = tk.Frame(inner, bg=T.BLUE_SOFT)
        left.pack(side="left")
        lbl(left, "Custom submission", "bold", T.BLUE, bg=T.BLUE_SOFT).pack(anchor="w")
        Btn(inner, "Load active theory", self.load_active, "secondary", pady=9).pack(side="right")
        lbl(inner, "Check candidates + complete set", "small", T.MUTED, bg=T.BLUE_SOFT).pack(side="right", padx=30)

        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x", pady=(22, 0))
        columns.grid_columnconfigure((0, 1), weight=1, uniform="v")
        self._theory(columns).grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        self._extensions(columns).grid(row=0, column=1, sticky="nsew", padx=(11, 0))
        if self.report is not None:
            self._result(parent)

    def _theory(self, parent):
        card = Card(parent, padx=22, pady=22)
        lbl(card.body, "Theory", "h2").pack(anchor="w")
        lbl(card.body, "Build it just like a new theory.", "small", T.MUTED).pack(anchor="w", pady=(4, 14))
        lbl(card.body, "Domain", "bold").pack(anchor="w", pady=(0, 8))
        row = tk.Frame(card.body, bg=T.WHITE)
        row.pack(fill="x")
        Btn(row, "Apply domain", self.apply_domain, "primary", padx=18, pady=10).pack(side="right", padx=(10, 0))
        self.domain_field = Field(row, "a, b, c", on_change=self._domain_typed, on_submit=self.apply_domain)
        self.domain_field.pack(side="left", fill="x", expand=True)
        self.domain_msg = lbl(card.body, "", "small", T.GREEN)
        self.domain_msg.pack(anchor="w", pady=(6, 14))
        self.domain_field.set(self.ws.scratch.domain_text)
        adapter = ScratchAdapter(self.ws)
        FactsPanel(card.body, self.app, adapter, self._changed, compact=True).pack(fill="x", pady=(0, 14))
        DefaultsPanel(card.body, self.app, adapter, self._changed, compact=True).pack(fill="x")
        return card

    def _extensions(self, parent):
        scratch = self.ws.scratch
        outer = tk.Frame(parent, bg=T.BG)
        card = Card(outer, padx=22, pady=22)
        card.pack(fill="x")
        lbl(card.body, "Your extensions", "h2").pack(anchor="w")
        lbl(card.body, "Add formulas individually, then add the whole extension.", "small", T.MUTED).pack(anchor="w", pady=(4, 14))
        head = tk.Frame(card.body, bg=T.WHITE)
        head.pack(fill="x", pady=(0, 8))
        lbl(head, "Added extensions", "bold").pack(side="left")
        lbl(head, plural(len(scratch.candidates), "candidate"), "small", T.MUTED).pack(side="right")
        if not scratch.candidates:
            lbl(card.body, "No candidates yet.", "small", T.FAINT).pack(anchor="w", pady=(0, 8))
        for index, formulas in enumerate(scratch.candidates):
            box = tk.Frame(card.body, bg=T.ROW)
            box.pack(fill="x", pady=4)
            top = tk.Frame(box, bg=T.ROW)
            top.pack(fill="x", padx=14, pady=(10, 0))
            lbl(top, f"E{index + 1}", "bold", bg=T.ROW).pack(side="left")
            Link(top, "Remove", lambda i=index: self._remove_candidate(i), fg=T.MUTED, font="small", bg=T.ROW).pack(side="right")
            Link(top, "Edit", lambda i=index: self._edit_candidate(i), font="small", bg=T.ROW).pack(side="right", padx=(0, 14))
            lbl(box, "Th({ " + ", ".join(fmt_formula(f) for f in formulas) + " })", "mono_small", T.INK, bg=T.ROW,
                wrap=True).pack(fill="x", padx=14, pady=(6, 12))

        draft = tk.Frame(card.body, bg=T.WHITE, highlightthickness=1, highlightbackground=T.BORDER)
        draft.pack(fill="x", pady=(14, 0))
        inner = tk.Frame(draft, bg=T.WHITE)
        inner.pack(fill="x", padx=18, pady=16)
        lbl(inner, "New extension", "bold").pack(anchor="w")
        lbl(inner, "Add each formula before adding this candidate.", "small", T.MUTED).pack(anchor="w", pady=(4, 10))
        for index, formula in enumerate(scratch.draft):
            row = tk.Frame(inner, bg=T.ROW)
            row.pack(fill="x", pady=3)
            lbl(row, f"{index + 1:02d}", "mono_small", T.FAINT, bg=T.ROW).pack(side="left", padx=(12, 14), pady=9)
            lbl(row, fmt_formula(formula), "mono", bg=T.ROW).pack(side="left")
            Link(row, "Remove", lambda i=index: self._remove_formula(i), fg=T.MUTED, font="small", bg=T.ROW).pack(side="right", padx=12)
        lbl(inner, "Add a formula", "bold").pack(anchor="w", pady=(14, 8))
        line = tk.Frame(inner, bg=T.WHITE)
        line.pack(fill="x")
        self.formula_button = Btn(line, "Add formula", self.add_formula, "secondary", padx=16, pady=9)
        self.formula_button.pack(side="right", padx=(10, 0))
        self.formula_field = Field(line, "Republican(nixon)", on_change=self._formula_typed, on_submit=self.add_formula)
        self.formula_field.pack(side="left", fill="x", expand=True)
        self.formula_msg = lbl(inner, "", "small", T.RED, wrap=True)
        self.formula_msg.pack(fill="x", pady=(6, 0))
        foot = tk.Frame(inner, bg=T.WHITE)
        foot.pack(fill="x", pady=(8, 0))
        Btn(foot, "Add extension", self.add_candidate, "primary", padx=20, pady=10).pack(side="right")
        lbl(foot, f"{plural(len(scratch.draft), 'formula')} in this draft", "small", T.MUTED).pack(side="left", pady=(8, 0))
        self._formula_typed()
        lbl(card.body, "Th(...) denotes deductive closure of the listed formulas.", "small", T.FAINT).pack(anchor="w", pady=(12, 0))
        return outer

    def _result(self, parent):
        r = self.report
        fg, soft, border = T.TONES[r.tone]
        eyebrow = {"red": "INCORRECT SUBMISSION", "green": "CORRECT SUBMISSION", "amber": "INCOMPLETE SUBMISSION"}[r.tone]
        box = tk.Frame(parent, bg=soft, highlightthickness=1, highlightbackground=border)
        box.pack(fill="x", pady=(22, 0))
        inner = tk.Frame(box, bg=soft)
        inner.pack(fill="x", padx=28, pady=24)
        lbl(inner, eyebrow, "eyebrow", fg).pack(anchor="w")
        lbl(inner, r.headline, "h2", fg).pack(anchor="w", pady=(10, 6))
        lbl(inner, r.message, "body", fg, wrap=True).pack(fill="x", pady=(0, 16))
        grid = tk.Frame(inner, bg=soft)
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1, uniform="res")
        for index, cand in enumerate(r.candidates):
            cell = tk.Frame(grid, bg=T.WHITE)
            cell.grid(row=index // 2, column=index % 2, sticky="ew", padx=(0 if index % 2 == 0 else 8, 8 if index % 2 == 0 else 0), pady=4)
            line = tk.Frame(cell, bg=T.WHITE)
            line.pack(fill="x", padx=18, pady=14)
            colour = T.GREEN if cand.valid is True else T.RED if cand.valid is False else T.AMBER
            lbl(line, cand.label, "bold").pack(side="left", padx=(0, 22))
            lbl(line, cand.status, "bold", colour).pack(side="left", padx=(0, 22))
            lbl(line, cand.detail, "small", T.MUTED).pack(side="left")
        complete = {True: "complete", False: "not yet correct", None: "unknown"}[r.complete]
        lbl(inner, f"Syntax: passed  ·  Domain: {'passed' if r.domain_ok else 'check constants'}  ·  "
                   f"Candidates: {r.correct} of {len(r.candidates)} correct  ·  Complete set: {complete}",
            "small", fg, wrap=True).pack(fill="x", pady=(14, 0))

    # ---------------------------------------------------------- behaviour
    def _changed(self):
        self.report = None
        self.render()

    def _domain_typed(self):
        ok, message = domain_status(self.domain_field.get())
        self.domain_field.set_error(not ok and bool(self.domain_field.get().strip()))
        self.domain_msg.configure(text=message if self.domain_field.get().strip() else "", fg=T.GREEN if ok else T.RED)

    def apply_domain(self):
        ok, _ = self.app.guard(self.ws.scratch_apply_domain, self.domain_field.get())
        if ok:
            self._changed()

    def _formula_typed(self):
        text = self.formula_field.get().strip()
        if not text:
            self.formula_field.set_error(False)
            self.formula_msg.configure(text="")
            self.formula_button.set_enabled(False)
            return
        try:
            parse_formula(text, self.ws.scratch_domain())
        except ValueError as error:
            self.formula_field.set_error(True)
            self.formula_msg.configure(text=str(error))
            self.formula_button.set_enabled(False)
        else:
            self.formula_field.set_error(False)
            self.formula_msg.configure(text="")
            self.formula_button.set_enabled(True)

    def add_formula(self):
        if not self.formula_button.enabled:
            return
        ok, _ = self.app.guard(self.ws.scratch_add_formula, self.formula_field.get())
        if ok:
            self._keep_report_and_render()

    def _keep_report_and_render(self):
        self.report = None
        self.render()

    def _remove_formula(self, index):
        self.ws.scratch_remove_formula(index)
        self._keep_report_and_render()

    def add_candidate(self):
        ok, _ = self.app.guard(self.ws.scratch_add_candidate)
        if ok:
            self._keep_report_and_render()

    def _edit_candidate(self, index):
        self.ws.scratch_edit_candidate(index)
        self._keep_report_and_render()

    def _remove_candidate(self, index):
        self.ws.scratch_remove_candidate(index)
        self._keep_report_and_render()

    def load_active(self):
        ok, _ = self.app.guard(self.ws.scratch_load_active)
        if ok:
            self._changed()
            self.app.toast("Loaded the active theory into the validator", "blue")

    def validate(self):
        def done(report):
            self.report = report
            self.render(keep_scroll=False)
            self.app.data_changed()
        self.app.run_task(self.ws.validate_submission, done, "Validating…")
