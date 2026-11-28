"""Base class shared by every screen."""
import tkinter as tk

from src.gui import theme as T
from src.gui.widgets import Btn, Card, ScrollFrame, lbl


class Page(tk.Frame):
    key = ""
    nav_number = ""
    nav_label = ""
    needs_theory = True          # shows an empty state when no theory is open
    crumb_is_theory = True       # breadcrumb shows the theory name (else nav_label)

    def __init__(self, app):
        super().__init__(app.page_host, bg=T.BG)
        self.app = app
        self.ws = app.ws
        self.scroll = ScrollFrame(self)
        self.scroll.pack(fill="both", expand=True)
        self.content = None

    # ---- lifecycle
    def show(self, keep_scroll=False):
        self.render(keep_scroll)

    def render(self, keep_scroll=True):
        position = self.scroll.canvas.yview()[0] if keep_scroll else 0.0
        if self.content is not None:
            self.content.destroy()
        self.content = tk.Frame(self.scroll.inner, bg=T.BG)
        self.content.pack(fill="both", expand=True, padx=T.PAGE_PAD, pady=(28, 40))
        if self.needs_theory and self.ws.current is None:
            self.build_empty(self.content)
        else:
            self.build(self.content)
        self.update_idletasks()
        self.scroll.canvas.yview_moveto(position)

    def build(self, parent):
        raise NotImplementedError

    def breadcrumb(self):
        if self.crumb_is_theory and self.ws.current is not None:
            return self.ws.current.name
        return self.nav_label

    # ---- shared pieces
    def header(self, parent, eyebrow, title, subtitle="", actions=()):
        row = tk.Frame(parent, bg=T.BG)
        row.pack(fill="x", pady=(0, 22))
        left = tk.Frame(row, bg=T.BG)
        left.pack(side="left", fill="x", expand=True)
        lbl(left, eyebrow.upper(), "eyebrow", T.MUTED).pack(anchor="w")
        lbl(left, title, "h1").pack(anchor="w", pady=(6, 4))
        if subtitle:
            lbl(left, subtitle, "body", T.MUTED, wrap=True).pack(anchor="w", fill="x")
        right = tk.Frame(row, bg=T.BG)
        right.pack(side="right", anchor="n", padx=(16, 0))
        buttons = []
        for text, command, kind in actions:
            button = Btn(right, text, command, kind, padx=20, pady=10)
            button.pack(side="left", padx=(10, 0))
            buttons.append(button)
        return buttons

    def build_empty(self, parent):
        self.header(parent, "Nothing open yet", self.nav_label or "Workspace", "")
        card = Card(parent, padx=32, pady=30)
        card.pack(fill="x")
        lbl(card.body, "No theory is open", "h2").pack(anchor="w")
        lbl(card.body, "Create a theory to start working, or load the classic Nixon diamond to explore "
                       "how default logic handles conflicting defaults.", "body", T.MUTED,
            wrap=True).pack(anchor="w", fill="x", pady=(6, 18))
        buttons = tk.Frame(card.body, bg=T.WHITE)
        buttons.pack(anchor="w")
        Btn(buttons, "Create a theory", lambda: self.app.go("theories")).pack(side="left")
        Btn(buttons, "Load the Nixon diamond example", self._load_example, "secondary").pack(side="left", padx=(10, 0))

    def _load_example(self):
        self.app.guard(self.ws.create_example)
        self.app.data_changed(rebuild=True)
        self.app.toast("Loaded “The Nixon diamond”", "green")

    @staticmethod
    def stat(parent, caption, value, font="stat", fg=T.INK, column=0, last=False):
        cell = tk.Frame(parent, bg=T.WHITE)
        cell.grid(row=0, column=column, sticky="nsew")
        parent.grid_columnconfigure(column, weight=1, uniform="stat")
        inner = tk.Frame(cell, bg=T.WHITE)
        inner.pack(fill="both", expand=True, padx=(0 if column == 0 else 24, 12))
        lbl(inner, caption.upper(), "eyebrow", T.MUTED).pack(anchor="w")
        lbl(inner, value, font, fg).pack(anchor="w", pady=(10, 0))
        if not last:
            tk.Frame(parent, width=1, bg=T.BORDER).grid(row=0, column=column, sticky="nse")
        return inner
