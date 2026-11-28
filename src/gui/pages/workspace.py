"""01 · Theory workspace"""
import tkinter as tk

from src.gui import theme as T
from src.gui.pages.base import Page
from src.gui.pages.panels import DefaultsPanel, FactsPanel, TheoryAdapter
from src.gui.widgets import Btn, Card, Field, lbl


# Main page for working on the theory
class WorkspacePage(Page):
    key = "workspace"
    nav_number = "01"
    nav_label = "Theory workspace"

    # Build the page widgets
    def build(self, parent):
        theory = self.ws.current
        self.header(parent, "Build your theory", theory.name,
                    "Define what you know, then explore what follows.",
                    actions=[("Generate extensions →", self.generate, "primary")])

        facts, defaults = self.ws.facts(), self.ws.defaults()
        stats = Card(parent, padx=28, pady=22)
        stats.pack(fill="x")
        cells = tk.Frame(stats.body, bg=T.WHITE)
        cells.pack(fill="x")
        self.stat(cells, "Facts (W)", f"{len(facts):02d}", column=0)
        self.stat(cells, "Default rules (D)", f"{len(defaults):02d}", column=1)
        self.stat(cells, "Logic", "First-order", "stat_text", column=2, last=True)

        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x", pady=(22, 0))
        columns.grid_columnconfigure((0, 1), weight=1, uniform="cols")
        adapter = TheoryAdapter(self.ws)
        FactsPanel(columns, self.app, adapter, self._changed).grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        DefaultsPanel(columns, self.app, adapter, self._changed).grid(row=0, column=1, sticky="nsew", padx=(11, 0))

    def _changed(self):
        self.app.data_changed(rebuild=True)

    # Run the extension generation
    def generate(self):
        def done(result):
            self.app.go("results")
            self.app.toast(f"{result.extension_count} extension(s) found", "green")

        self.app.run_task(self.ws.generate_extensions, done, "Generating extensions…")
