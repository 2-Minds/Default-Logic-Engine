"""06 · Active theories"""
import tkinter as tk

from src.gui import theme as T
from src.gui.formatting import fmt_edited, plural
from src.gui.pages.base import Page
from src.gui.controller import domain_status
from src.gui.widgets import Btn, Card, Field, lbl


class TheoriesPage(Page):
    key = "theories"
    nav_number = "06"
    nav_label = "Active theories"
    needs_theory = False
    crumb_is_theory = False

    def __init__(self, app):
        super().__init__(app)
        self.query = ""
        self.pending = None

    def show(self, keep_scroll=False):
        if self.pending not in self.ws.entries:
            self.pending = None
        super().show(keep_scroll)

    def build(self, parent):
        self.header(parent, "Manage your workspace", "Active theories",
                    "Open a theory, start a new one, or remove a theory you no longer need.")
        columns = tk.Frame(parent, bg=T.BG)
        columns.pack(fill="x")
        columns.grid_columnconfigure(0, weight=3, uniform="t")
        columns.grid_columnconfigure(1, weight=2, uniform="t")
        left = tk.Frame(columns, bg=T.BG)
        left.grid(row=0, column=0, sticky="new", padx=(0, 12))
        right = tk.Frame(columns, bg=T.BG)
        right.grid(row=0, column=1, sticky="new", padx=(12, 0))
        self._list(left)
        info = tk.Frame(left, bg=T.BLUE_SOFT)
        info.pack(fill="x", pady=(22, 0))
        lbl(info, "A separate context for every theory", "h3", T.BLUE, bg=T.BLUE_SOFT).pack(anchor="w", padx=26, pady=(20, 6))
        lbl(info, "Facts, defaults, domain, interpretations, and saved versions belong to the selected theory. "
                  "All activity keeps a workspace-wide record.", "small", T.MUTED, bg=T.BLUE_SOFT,
            wrap=True).pack(fill="x", padx=26)
        lbl(info, "Opening a theory switches the context across all reasoning views.", "small", T.FAINT,
            bg=T.BLUE_SOFT, wrap=True).pack(fill="x", padx=26, pady=(6, 20))
        self._add(right)
        if self.pending:
            self._delete(right)

    def _list(self, parent):
        card = Card(parent, padx=24, pady=22)
        card.pack(fill="x")
        head = tk.Frame(card.body, bg=T.WHITE)
        head.pack(fill="x", pady=(0, 14))
        lbl(head, "Your theories", "h2").pack(side="left")
        lbl(head, f"{len(self.ws.entries)} active", "small", T.MUTED).pack(side="right", pady=(6, 0))
        self.search = Field(card.body, "Search theories…", font="body", on_change=self._search)
        self.search.pack(fill="x", pady=(0, 12))
        self.rows = tk.Frame(card.body, bg=T.WHITE)
        self.rows.pack(fill="x")
        if self.query:
            self.search.set(self.query)      # triggers _search -> fills the rows
        else:
            self._fill_rows()

    def _search(self):
        self.query = self.search.get().strip()
        self._fill_rows()

    def _fill_rows(self):
        for child in self.rows.winfo_children():
            child.destroy()
        summaries = self.ws.summaries(self.query)
        if not summaries:
            lbl(self.rows, "No theory matches." if self.query else "No theories yet — add one on the right.",
                "small", T.FAINT).pack(anchor="w", pady=10)
        for s in summaries:
            box = tk.Frame(self.rows, bg=T.BG if s.is_current else T.WHITE, highlightthickness=1,
                           highlightbackground=T.BORDER)
            box.pack(fill="x", pady=5)
            inner = tk.Frame(box, bg=box["bg"])
            inner.pack(fill="x", padx=20, pady=16)
            top = tk.Frame(inner, bg=box["bg"])
            top.pack(fill="x")
            lbl(top, s.theory.name, "h3").pack(side="left")
            if s.is_current:
                lbl(top, "Current", "small", T.BLUE).pack(side="right")
            lbl(inner, f"{plural(s.facts, 'fact')} · {plural(s.defaults, 'default')} · "
                       f"{plural(s.domain_size, 'domain element')}", "small", T.MUTED).pack(anchor="w", pady=(6, 12))
            foot = tk.Frame(inner, bg=box["bg"])
            foot.pack(fill="x")
            lbl(foot, fmt_edited(s.edited_at), "small", T.FAINT).pack(side="left", pady=(10, 0))
            Btn(foot, "Delete", lambda t=s.theory.id: self._ask_delete(t), "dangerlink", padx=16, pady=8,
                font="small_bold").pack(side="right", padx=(8, 0))
            Btn(foot, "Open theory", lambda t=s.theory.id: self._open(t), "secondary", padx=18, pady=8,
                font="small_bold").pack(side="right")

    def _add(self, parent):
        card = Card(parent, padx=24, pady=22)
        card.pack(fill="x")
        lbl(card.body, "Add theory", "h2").pack(anchor="w")
        lbl(card.body, "Start with a name and a domain.", "small", T.MUTED).pack(anchor="w", pady=(4, 18))
        lbl(card.body, "Theory name", "bold").pack(anchor="w", pady=(0, 8))
        self.name_field = Field(card.body, "Birds on the island", font="body", on_submit=self.add)
        self.name_field.pack(fill="x")
        lbl(card.body, "Domain", "bold").pack(anchor="w", pady=(16, 8))
        self.domain_field = Field(card.body, "tweety, polly", font="mono", on_change=self._domain_typed, on_submit=self.add)
        self.domain_field.pack(fill="x")
        self.domain_msg = lbl(card.body, "Separate constants with commas.", "small", T.FAINT, wrap=True)
        self.domain_msg.pack(fill="x", pady=(6, 14))
        lbl(card.body, "Logic: First-order default logic", "small", T.MUTED).pack(anchor="w", pady=(0, 16))
        Btn(card.body, "Add theory", self.add, "primary", pady=13).pack(fill="x")

    def _delete(self, parent):
        theory = self.ws.entries[self.pending]
        box = tk.Frame(parent, bg=T.RED_SOFT, highlightthickness=1, highlightbackground=T.RED_BORDER)
        box.pack(fill="x", pady=(22, 0))
        inner = tk.Frame(box, bg=T.RED_SOFT)
        inner.pack(fill="x", padx=24, pady=22)
        lbl(inner, f"Delete “{theory.name}”?", "h2", T.RED, bg=T.RED_SOFT, wrap=True).pack(fill="x")
        lbl(inner, "This removes its facts, defaults, interpretations, and saved versions. This cannot be undone.",
            "small", T.MUTED, bg=T.RED_SOFT, wrap=True).pack(fill="x", pady=(8, 16))
        lbl(inner, "Type the theory name to confirm", "bold", bg=T.RED_SOFT).pack(anchor="w", pady=(0, 8))
        self.confirm_field = Field(inner, theory.name, font="body", on_change=self._confirm_typed,
                                   on_submit=self.delete)
        self.confirm_field.pack(fill="x")
        self.pending_msg = lbl(inner, "Deletion pending · no changes applied", "small", T.RED, bg=T.RED_SOFT)
        self.pending_msg.pack(anchor="w", pady=(8, 16))
        row = tk.Frame(inner, bg=T.RED_SOFT)
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="d")
        Btn(row, "Cancel", self._cancel, "secondary", pady=11).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.delete_button = Btn(row, "Delete theory", self.delete, "danger", pady=11)
        self.delete_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.delete_button.set_enabled(False)

    # ---------------------------------------------------------- behaviour
    def _domain_typed(self):
        text = self.domain_field.get().strip()
        if not text:
            self.domain_field.set_error(False)
            self.domain_msg.configure(text="Separate constants with commas.", fg=T.FAINT)
            return
        ok, message = domain_status(text)
        self.domain_field.set_error(not ok)
        self.domain_msg.configure(text=message, fg=T.GREEN if ok else T.RED)

    def _confirm_typed(self):
        theory = self.ws.entries.get(self.pending)
        typed = self.confirm_field.get().strip()
        match = theory is not None and typed == theory.name
        self.delete_button.set_enabled(match)
        self.pending_msg.configure(text="Name matches · ready to delete" if match else
                                   "Deletion pending · no changes applied")

    def _open(self, theory_id):
        self.app.open_theory(theory_id)
        self.app.toast("Theory opened", "blue")

    def add(self):
        ok, theory = self.app.guard(self.ws.create_theory, self.name_field.get(), self.domain_field.get())
        if ok:
            self.app.data_changed(rebuild=True)
            self.app.toast(f"Added and opened “{theory.name}”", "green")

    def _ask_delete(self, theory_id):
        self.pending = theory_id
        self.render()

    def _cancel(self):
        self.pending = None
        self.render()

    def delete(self):
        if not self.delete_button.enabled:
            return
        ok, name = self.app.guard(self.ws.delete_theory, self.pending, self.confirm_field.get())
        if ok:
            self.pending = None
            self.app.data_changed(rebuild=True)
            self.app.toast(f"Deleted “{name}”", "blue")
