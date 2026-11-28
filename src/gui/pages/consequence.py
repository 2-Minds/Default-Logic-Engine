"""03 · Consequence checker"""
import tkinter as tk

from src.gui import theme as T
from src.gui.controller import parse_formula
from src.gui.pages.base import Page
from src.gui.pages.results import bind_click
from src.gui.widgets import Btn, Card, Field, lbl, sep

MODES = [("classical", "Classical entailment", "Follows from facts alone"),
         ("credulous", "Credulous", "True in at least one extension"),
         ("skeptical", "Skeptical", "True in every extension")]
ORANGE = "#B8501D"


def names(labels):
    return ", ".join(labels)


class ConsequencePage(Page):
    key = "consequence"
    nav_number = "03"
    nav_label = "Consequence checker"

    def __init__(self, app):
        super().__init__(app)
        self.mode = "credulous"
        self.text = ""
        self.report = None
        self._key = None

    def show(self, keep_scroll=False):
        theory = self.ws.current
        key = (theory.id, id(self.ws.last_result(theory))) if theory else None
        if key != self._key:
            self._key = key
            self.report = None
        super().show(keep_scroll)

    def build(self, parent):
        self.header(parent, "Ask a precise question", "Consequence checker",
                    "Find out whether a formula follows—and under which interpretation.")
        card = Card(parent, padx=28, pady=24)
        card.pack(fill="x")
        lbl(card.body, "Formula to check", "bold").pack(anchor="w", pady=(0, 10))
        row = tk.Frame(card.body, bg=T.WHITE)
        row.pack(fill="x")
        self.button = Btn(row, "Check consequence", self.check, "primary", padx=26, pady=14)
        self.button.pack(side="right", padx=(18, 0))
        self.field = Field(row, "e.g. Peaceful(nixon)", font="mono", on_change=self._typed,
                           on_submit=self.check, padx=16, pady=13)
        self.field.pack(side="left", fill="x", expand=True)
        self.feedback = lbl(card.body, "", "small", T.GREEN, wrap=True)
        self.feedback.pack(fill="x", pady=(8, 0))
        lbl(card.body, "Choose a reasoning mode", "bold").pack(anchor="w", pady=(22, 10))
        modes = tk.Frame(card.body, bg=T.WHITE)
        modes.pack(fill="x")
        modes.grid_columnconfigure((0, 1, 2), weight=1, uniform="m")
        for column, (key, title, sub) in enumerate(MODES):
            self._mode_card(modes, column, key, title, sub)
        self.field.set(self.text)

        if self.report is None:
            hint = Card(parent, padx=28, pady=24)
            hint.pack(fill="x", pady=(22, 0))
            lbl(hint.body, "Results appear here", "h3").pack(anchor="w")
            lbl(hint.body, "Type a formula such as Peaceful(nixon), pick a mode and press Check consequence. "
                           "All three questions are answered at once; the mode chooses which one is highlighted.",
                "small", T.MUTED, wrap=True).pack(fill="x", pady=(6, 0))
            return
        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x", pady=(22, 0))
        columns.grid_columnconfigure(0, weight=5, uniform="c")
        columns.grid_columnconfigure(1, weight=3, uniform="c")
        left = tk.Frame(columns, bg=T.BG)
        left.grid(row=0, column=0, sticky="new", padx=(0, 12))
        right = tk.Frame(columns, bg=T.BG)
        right.grid(row=0, column=1, sticky="new", padx=(12, 0))
        self._banner(left)
        self._table(left)
        self._questions(right)

    # ------------------------------------------------------------ pieces
    def _mode_card(self, parent, column, key, title, sub):
        active = key == self.mode
        box = tk.Frame(parent, bg=T.BLUE_SOFT if active else T.WHITE, highlightthickness=1,
                       highlightbackground=T.BLUE if active else T.BORDER)
        box.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0 if column == 2 else 8))
        inner = tk.Frame(box, bg=box["bg"])
        inner.pack(fill="x", padx=16, pady=14)
        dot = tk.Canvas(inner, width=18, height=18, bg=box["bg"], highlightthickness=0)
        dot.pack(side="left", anchor="n", padx=(0, 12), pady=2)
        dot.create_oval(2, 2, 16, 16, outline=T.BLUE if active else T.BORDER_STRONG, width=1.5, fill=T.WHITE)
        if active:
            dot.create_oval(6, 6, 12, 12, outline=T.BLUE, fill=T.BLUE)
        text = tk.Frame(inner, bg=box["bg"])
        text.pack(side="left", fill="x", expand=True)
        lbl(text, title, "bold", T.BLUE if active else T.INK).pack(anchor="w")
        lbl(text, sub, "small", T.MUTED).pack(anchor="w", pady=(3, 0))
        bind_click(box, lambda k=key: self._set_mode(k))

    def _banner(self, parent):
        r, mode = self.report, self.mode
        if mode == "classical":
            eyebrow = "CLASSICAL ENTAILMENT"
            if r.classical is True:
                tone, title, detail = "green", "Yes, it follows from the facts.", f"{r.formula_text} is entailed by W alone."
            elif r.classical is False:
                tone, title, detail = "red", "No, not entailed by the facts alone.", f"{r.formula_text} does not follow from W without applying defaults."
            else:
                tone, title, detail = "amber", "Undecided.", "The proof search reached its limit before reaching a conclusion."
            small = r.classical_message
        elif mode == "credulous":
            eyebrow = "CREDULOUS CONSEQUENCE"
            count = len(r.supporting)
            if r.credulous:
                tone, title = "green", "Yes, true in some extensions."
                others = [lab for lab, outcome, _e in r.rows if outcome != "Supports"]
                detail = (f"{r.formula_text} is supported by {names(r.supporting)}"
                          + (f", but rejected by {names(r.rejecting)}." if r.rejecting else
                             (f", but not derived in {names(others)}." if others else ".")))
            else:
                tone, title = "red", "No, not true in any extension."
                detail = f"{r.formula_text} is not supported by any extension."
            small = f"{count} of {r.extension_count} extensions supports this formula." if count == 1 else \
                    f"{count} of {r.extension_count} extensions support this formula."
        else:
            eyebrow = "SKEPTICAL CONSEQUENCE"
            if r.skeptical:
                tone, title = "green", "Yes, true in every extension."
                detail = f"Every extension contains {r.formula_text}."
            else:
                tone, title = "red", "No, not true in every extension."
                missing = [lab for lab, outcome, _e in r.rows if outcome != "Supports"]
                detail = (f"{r.formula_text} is missing from {names(missing)}." if missing
                          else "There are no extensions to support it.")
            small = f"{len(r.supporting)} of {r.extension_count} extensions support this formula."
        fg, soft, border = T.TONES[tone]
        box = tk.Frame(parent, bg=soft, highlightthickness=1, highlightbackground=border)
        box.pack(fill="x")
        inner = tk.Frame(box, bg=soft)
        inner.pack(fill="x", padx=28, pady=24)
        lbl(inner, eyebrow, "eyebrow", fg).pack(anchor="w")
        lbl(inner, title, "h2", fg).pack(anchor="w", pady=(10, 8))
        lbl(inner, detail, "body", fg, wrap=True).pack(fill="x")
        if small:
            lbl(inner, small, "small", fg, wrap=True).pack(fill="x", pady=(10, 0))

    def _table(self, parent):
        card = Card(parent, padx=28, pady=22)
        card.pack(fill="x", pady=(22, 0))
        lbl(card.body, "Support by extension", "h2").pack(anchor="w", pady=(0, 14))
        grid = tk.Frame(card.body, bg=T.WHITE)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=2, uniform="t")
        grid.grid_columnconfigure(1, weight=2, uniform="t")
        grid.grid_columnconfigure(2, weight=3, uniform="t")
        for column, head in enumerate(("EXTENSION", "OUTCOME", "EVIDENCE")):
            lbl(grid, head, "eyebrow", T.MUTED).grid(row=0, column=column, sticky="w", pady=(0, 10))
        colours = {"Supports": T.GREEN, "Rejects": ORANGE, "Not derived": T.MUTED}
        for index, (label, outcome, evidence) in enumerate(self.report.rows):
            top = 1 + index * 2
            tk.Frame(grid, height=1, bg=T.BORDER).grid(row=top, column=0, columnspan=3, sticky="ew")
            lbl(grid, label, "bold", T.BLUE).grid(row=top + 1, column=0, sticky="w", pady=14)
            lbl(grid, outcome, "body", colours.get(outcome, T.INK)).grid(row=top + 1, column=1, sticky="w")
            lbl(grid, evidence, "mono", T.INK).grid(row=top + 1, column=2, sticky="w")
        sep(card.body).pack(fill="x", pady=(0, 14))
        lbl(card.body, f"Based on the {self.report.extension_count} extensions generated from theory v{self.report.version_number}.",
            "small", T.FAINT, wrap=True).pack(fill="x")

    def _questions(self, parent):
        r = self.report
        card = Card(parent, padx=26, pady=22)
        card.pack(fill="x")
        lbl(card.body, "One formula, three questions", "h2").pack(anchor="w", pady=(0, 16))
        rejecting = r.rejecting
        no_support = [lab for lab, outcome, _e in r.rows if outcome != "Supports"]
        items = [
            ("01", "Classical entailment", "Does it follow from the initial facts?",
             ("Entailed by W.", T.GREEN) if r.classical is True else
             ("Not entailed by W alone.", T.MUTED) if r.classical is False else ("Search limit reached.", T.AMBER)),
            ("02", "Credulous", "Does any extension support it?",
             (f"Yes. {names(r.supporting)} {'supports' if len(r.supporting) == 1 else 'support'} the formula.", T.GREEN)
             if r.credulous else ("No. No extension supports it.", T.MUTED)),
            ("03", "Skeptical", "Do all extensions support it?",
             ("Yes. Every extension contains it.", T.GREEN) if r.skeptical else
             ((f"No. {names(rejecting)} contains its negation.", T.MUTED) if rejecting else
              (f"No. {names(no_support)} does not derive it." if no_support else "No. There are no extensions.", T.MUTED))),
        ]
        for number, title, question, (answer, colour) in items:
            row = tk.Frame(card.body, bg=T.WHITE)
            row.pack(fill="x", pady=(0, 18))
            lbl(row, number, "mono_small", T.FAINT).pack(side="left", anchor="n", padx=(0, 16), pady=2)
            text = tk.Frame(row, bg=T.WHITE)
            text.pack(side="left", fill="x", expand=True)
            lbl(text, title, "bold").pack(anchor="w")
            lbl(text, question, "small", T.MUTED, wrap=True).pack(fill="x", pady=(4, 4))
            lbl(text, answer, "small", colour, wrap=True).pack(fill="x")
        sep(card.body).pack(fill="x", pady=(2, 12))
        lbl(card.body, "No supporting extension = unsupported.", "small", T.FAINT, wrap=True).pack(fill="x")
        lbl(card.body, "A rejection means the negation is present.", "small", T.FAINT, wrap=True).pack(fill="x")

    # ----------------------------------------------------------- behaviour
    def _typed(self):
        self.text = self.field.get()
        text = self.text.strip()
        if not text:
            self.field.set_error(False)
            self.feedback.configure(text="")
            self.button.set_enabled(False)
            return
        try:
            parse_formula(text, self.ws.domain_of(self.ws.current))
        except ValueError as error:
            self.field.set_error(True)
            self.feedback.configure(text=str(error), fg=T.RED)
            self.button.set_enabled(False)
        else:
            self.field.set_error(False)
            self.feedback.configure(text="Valid formula", fg=T.GREEN)
            self.button.set_enabled(True)

    def _set_mode(self, key):
        self.mode = key
        self.render()

    def check(self):
        if not self.button.enabled:
            return
        text, mode = self.field.get().strip(), self.mode

        def done(report):
            self.report = report
            self._key = (self.ws.current.id, id(self.ws.last_result(self.ws.current)))
            self.render(keep_scroll=False)

        self.app.run_task(lambda: self.ws.check_consequence(text, mode), done, "Checking…")
