"""02 · Reasoning results"""
import tkinter as tk
from datetime import datetime
from tkinter import messagebox

from src.gui import theme as T
from src.gui.formatting import fmt_ms
from src.gui.pages.base import Page
from src.gui.widgets import Btn, Card, lbl

NUMBER_WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}


def bind_click(widget, callback):
    widget.bind("<Button-1>", lambda e: callback())
    try:
        widget.configure(cursor="hand2")
    except tk.TclError:
        pass
    for child in widget.winfo_children():
        bind_click(child, callback)


def relative(moment):
    seconds = (datetime.now() - moment).total_seconds()
    if seconds < 45:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60) or 1} min ago"
    return f"at {moment.strftime('%H:%M')}"


class ResultsPage(Page):
    key = "results"
    nav_number = "02"
    nav_label = "Reasoning results"

    def __init__(self, app):
        super().__init__(app)
        self.selected = 0
        self._theory_id = None

    def show(self, keep_scroll=False):
        theory = self.ws.current
        if theory is not None and theory.id != self._theory_id:
            self._theory_id = theory.id
            self.selected = 0
        super().show(keep_scroll)

    # ---------------------------------------------------------------- build
    def build(self, parent):
        theory = self.ws.current
        result = self.ws.last_result(theory)
        info = self.ws.run_info(theory)
        if result is None:
            subtitle = "Generate extensions to see what follows from your facts and defaults."
        elif result.extension_count == 0:
            subtitle = "No consistent extension exists for these facts and defaults."
        elif result.extension_count == 1:
            subtitle = "One consistent way to extend the facts."
        else:
            word = NUMBER_WORDS.get(result.extension_count, str(result.extension_count))
            subtitle = f"{word} consistent ways to extend the same set of facts."
        actions = []
        if result is not None:
            actions.append(("Validate extensions", self.validate, "secondary"))
        actions.append(("Run again" if result is not None else "Generate extensions", self.run, "primary"))
        self.header(parent, "Explore the outcomes", "Reasoning results", subtitle, actions)

        status = Card(parent, padx=28, pady=22)
        status.pack(fill="x")
        cells = tk.Frame(status.body, bg=T.WHITE)
        cells.pack(fill="x")
        version = f"v{info['version']}" if info else f"v{self.ws.version_number(theory)}"
        self.stat(cells, "Run status", "Completed" if result is not None else "Not run yet",
                  "stat_text", T.GREEN if result is not None else T.MUTED, 0)
        self.stat(cells, "Elapsed time", fmt_ms(result.execution_time) if result and result.execution_time else "—", "stat", T.INK, 1)
        self.stat(cells, "Extensions found", f"{result.extension_count:02d}" if result is not None else "—", "stat", T.INK, 2)
        self.stat(cells, "Source theory", f"{theory.name} · {version}", "h3", T.INK, 3, last=True)

        if result is None:
            card = Card(parent, padx=32, pady=28)
            card.pack(fill="x", pady=(22, 0))
            lbl(card.body, "No results yet", "h2").pack(anchor="w")
            lbl(card.body, "Reiter extensions are the consistent ways to apply your default rules to your facts. "
                           "Generate them to inspect each outcome and how it was built.", "body", T.MUTED,
                wrap=True).pack(anchor="w", fill="x", pady=(6, 0))
            return
        if result.extension_count == 0:
            card = Card(parent, padx=32, pady=28)
            card.pack(fill="x", pady=(22, 0))
            lbl(card.body, "No extension found", "h2").pack(anchor="w")
            lbl(card.body, "Every way of applying the defaults leads to a contradiction with the facts. "
                           "Check the facts for conflicts on the Theory workspace.", "body", T.MUTED,
                wrap=True).pack(anchor="w", fill="x", pady=(6, 0))
            return

        self.selected = min(self.selected, result.extension_count - 1)
        views = [self.ws.extension_view(i, result, theory) for i in range(result.extension_count)]
        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="both", pady=(22, 0))
        columns.grid_columnconfigure(0, weight=2, uniform="r")
        columns.grid_columnconfigure(1, weight=5, uniform="r")
        self._left(columns, views, result, info).grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = tk.Frame(columns, bg=T.BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        self._detail(right, views[self.selected])
        self._trace(right, views[self.selected])

    def _left(self, parent, views, result, info):
        card = Card(parent, padx=20, pady=20)
        lbl(card.body, "Extensions", "h2").pack(anchor="w")
        lbl(card.body, "Select an outcome to inspect.", "small", T.MUTED).pack(anchor="w", pady=(4, 12))
        for view in views:
            active = view.index == self.selected
            box = tk.Frame(card.body, bg=T.BLUE_SOFT if active else T.WHITE, highlightthickness=1,
                           highlightbackground=T.BLUE if active else T.BORDER)
            box.pack(fill="x", pady=5)
            inner = tk.Frame(box, bg=box["bg"])
            inner.pack(fill="x", padx=16, pady=14)
            top = tk.Frame(inner, bg=box["bg"])
            top.pack(fill="x")
            lbl(top, view.label, "h3", T.BLUE if active else T.INK).pack(side="left")
            if active:
                lbl(top, "Selected", "small", T.BLUE).pack(side="right")
            lbl(inner, view.preview, "mono", T.INK, wrap=True).pack(fill="x", pady=(8, 6))
            lbl(inner, view.footer, "small", T.MUTED, wrap=True).pack(fill="x")
            bind_click(box, lambda i=view.index: self._select(i))
        tk.Frame(card.body, height=14, bg=T.WHITE).pack()
        if len(views) > 1:
            lbl(card.body, f"WHY {NUMBER_WORDS.get(len(views), len(views)).upper()} EXTENSIONS?", "eyebrow", T.MUTED).pack(anchor="w", pady=(6, 8))
            text = ("The defaults conflict. Each extension accepts one conclusion and blocks "
                    "the other to remain consistent.")
        else:
            lbl(card.body, "WHY ONE EXTENSION?", "eyebrow", T.MUTED).pack(anchor="w", pady=(6, 8))
            text = "No defaults conflict: every applicable default can be applied together."
        lbl(card.body, text, "small", T.MUTED, wrap=True).pack(fill="x")
        if info:
            lbl(card.body, f"Run #{info['run']:03d}  ·  Theory v{info['version']}  ·  Generated {relative(info['at'])}",
                "small", T.FAINT, wrap=True).pack(fill="x", pady=(18, 0))
        return card

    def _detail(self, parent, view):
        card = Card(parent, padx=24, pady=20)
        card.pack(fill="x")
        head = tk.Frame(card.body, bg=T.WHITE)
        head.pack(fill="x")
        lbl(head, f"Extension {view.label}", "h2").pack(side="left")
        if view.consistent is True:
            lbl(head, "Consistent", "small", T.GREEN).pack(side="right")
        elif view.consistent is False:
            lbl(head, "Inconsistent", "small", T.RED).pack(side="right")
        lbl(card.body, "Generating formulas · deductive closure is implicit", "small", T.MUTED).pack(anchor="w", pady=(4, 10))
        for number, (text, tag, kind) in enumerate(view.formulas, 1):
            row = tk.Frame(card.body, bg=T.WHITE)
            row.pack(fill="x", pady=7)
            lbl(row, f"{number:02d}", "mono_small", T.FAINT).pack(side="left", padx=(0, 18))
            lbl(row, text, "mono", T.BLUE if kind == "derived" else T.INK).pack(side="left")
            lbl(row, tag, "small", T.BLUE if kind == "derived" else T.FAINT).pack(side="right")

    def _trace(self, parent, view):
        card = Card(parent, padx=24, pady=20)
        card.pack(fill="x", pady=(22, 0))
        lbl(card.body, "Reasoning trace", "h2").pack(anchor="w")
        lbl(card.body, f"How {view.label} was constructed", "small", T.MUTED).pack(anchor="w", pady=(4, 12))
        for number, (title, detail) in enumerate(view.trace, 1):
            row = tk.Frame(card.body, bg=T.WHITE)
            row.pack(fill="x", pady=8)
            tk.Label(row, text=f"{number:02d}", font=T.FONTS["mono_small"], fg=T.BLUE, bg=T.BLUE_SOFT,
                     width=3, pady=6).pack(side="left", anchor="n", padx=(0, 16))
            text = tk.Frame(row, bg=T.WHITE)
            text.pack(side="left", fill="x", expand=True)
            lbl(text, title, "bold").pack(anchor="w")
            lbl(text, detail, "small", T.MUTED, wrap=True).pack(fill="x", pady=(3, 0))

    # -------------------------------------------------------------- actions
    def _select(self, index):
        self.selected = index
        self.render()

    def run(self):
        def done(result):
            self.selected = 0
            self.render()
            self.app.toast(f"{result.extension_count} extension(s) found", "green")
        self.app.run_task(self.ws.generate_extensions, done, "Generating extensions…")

    def validate(self):
        def done(reports):
            ok = sum(1 for _, r in reports if r.is_valid)
            lines = []
            for label, report in reports:
                lines.append(f"{label}: {report.message}")
                lines += [f"    ✓ {c}" for c in report.passed_checks]
                lines += [f"    ✗ {c}" for c in report.failed_checks]
                lines += [f"    ? {c}" for c in report.inconclusive_checks]
            self.app.toast(f"{ok} of {len(reports)} extensions are valid", "green" if ok == len(reports) else "red")
            messagebox.showinfo("Extension validation", "\n".join(lines), parent=self.app)
            self.app.data_changed()
        self.app.run_task(self.ws.validate_generated, done, "Validating…")
