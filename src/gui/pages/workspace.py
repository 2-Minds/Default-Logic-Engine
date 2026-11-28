"""01 · Theory workspace"""
import tkinter as tk

from src.gui import theme as T
from src.gui.controller import domain_status
from src.gui.pages.base import Page
from src.gui.pages.panels import DefaultsPanel, FactsPanel, TheoryAdapter
from src.gui.widgets import Btn, Card, Field, lbl


class WorkspacePage(Page):
    key = "workspace"
    nav_number = "01"
    nav_label = "Theory workspace"

    def build(self, parent):
        theory = self.ws.current
        self.header(parent, "Build your theory", theory.name,
                    "Define what you know, then explore what follows.",
                    actions=[("Generate extensions →", self.generate, "primary")])

        facts, defaults = self.ws.facts(), self.ws.defaults()
        domain = self.ws.domain_of(theory)
        stats = Card(parent, padx=28, pady=22)
        stats.pack(fill="x")
        cells = tk.Frame(stats.body, bg=T.WHITE)
        cells.pack(fill="x")
        self.stat(cells, "Facts (W)", f"{len(facts):02d}", column=0)
        self.stat(cells, "Default rules (D)", f"{len(defaults):02d}", column=1)
        shown = "{ " + ", ".join(domain) + " }"
        self.stat(cells, "Domain", shown if len(shown) <= 26 else shown[:23] + "… }", "stat_text", column=2)
        self.stat(cells, "Logic", "First-order", "stat_text", column=3, last=True)

        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x", pady=(22, 0))
        columns.grid_columnconfigure((0, 1), weight=1, uniform="cols")
        adapter = TheoryAdapter(self.ws)
        FactsPanel(columns, self.app, adapter, self._changed).grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        DefaultsPanel(columns, self.app, adapter, self._changed).grid(row=0, column=1, sticky="nsew", padx=(11, 0))
        self._domain_card(parent, domain)

    def _domain_card(self, parent, domain):
        card = Card(parent, padx=28, pady=22)
        card.pack(fill="x", pady=(22, 0))
        row = tk.Frame(card.body, bg=T.WHITE)
        row.pack(fill="x")
        row.grid_columnconfigure(1, weight=1)
        left = tk.Frame(row, bg=T.WHITE)
        left.grid(row=0, column=0, sticky="w", padx=(0, 40))
        lbl(left, "Domain", "h2").pack(anchor="w")
        lbl(left, "Enter the objects in this theory’s universe.", "small", T.MUTED).pack(anchor="w", pady=(4, 2))
        lbl(left, "Separate constants with commas.", "small", T.FAINT).pack(anchor="w")
        middle = tk.Frame(row, bg=T.WHITE)
        middle.grid(row=0, column=1, sticky="ew", padx=(0, 20))
        self.domain_field = Field(middle, "nixon, …", on_change=self._domain_typed, on_submit=self._apply_domain)
        self.domain_field.pack(fill="x")
        self.domain_msg = lbl(middle, "", "small", T.GREEN)
        self.domain_msg.pack(anchor="w", pady=(6, 0))
        self.apply_button = Btn(row, "Apply domain", self._apply_domain, "primary", padx=22, pady=11)
        self.apply_button.grid(row=0, column=2, sticky="e")
        self.domain_field.set(", ".join(domain))   # triggers _domain_typed once everything exists

    def _domain_typed(self):
        ok, message = domain_status(self.domain_field.get())
        self.domain_field.set_error(not ok and bool(self.domain_field.get().strip()))
        self.domain_msg.configure(text=message, fg=T.GREEN if ok else T.RED)
        self.apply_button.set_enabled(ok)

    def _apply_domain(self):
        ok, changed = self.app.guard(self.ws.set_domain, self.domain_field.get())
        if ok:
            self.app.data_changed(rebuild=True)
            self.app.toast("Domain updated" if changed else "Domain is already up to date", "green" if changed else "blue")

    def _changed(self):
        self.app.data_changed(rebuild=True)

    def generate(self):
        def done(result):
            self.app.go("results")
            self.app.toast(f"{result.extension_count} extension(s) found", "green")

        self.app.run_task(self.ws.generate_extensions, done, "Generating extensions…")
