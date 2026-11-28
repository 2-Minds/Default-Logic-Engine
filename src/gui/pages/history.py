"""07 · History"""
import tkinter as tk
from datetime import datetime

from src.gui import theme as T
from src.gui.controller import EVENT_CATEGORIES
from src.gui.formatting import fmt_clock, fmt_default, fmt_formula, fmt_long_date, fmt_when, plural
from src.gui.pages.base import Page
from src.gui.widgets import Btn, Card, Dropdown, lbl, sep

TONE_COLOURS = {"green": T.GREEN, "red": T.RED, "blue": T.BLUE, "gray": T.INK}
MAX_EVENTS = 150


class HistoryPage(Page):
    key = "history"
    nav_number = "07"
    nav_label = "History"
    needs_theory = False
    crumb_is_theory = False

    def __init__(self, app):
        super().__init__(app)
        self.filter_theory = "All theories"
        self.filter_type = "All event types"

    def build(self, parent):
        theory = self.ws.current
        actions = [("Save theory version", self.save, "primary")] if theory else []
        self.header(parent, "Revisit your work", "History",
                    "Saved versions of a theory, plus a separate record of everything in your workspace.", actions)
        top = tk.Frame(parent, bg=T.BG)
        top.pack(fill="x")
        top.grid_columnconfigure((0, 1), weight=1, uniform="h")
        left = Card(top, padx=24, pady=20)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = Card(top, padx=24, pady=20)
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        lbl(left.body, "THEORY HISTORY", "eyebrow", T.MUTED).pack(anchor="w")
        row = tk.Frame(left.body, bg=T.WHITE)
        row.pack(fill="x", pady=(10, 0))
        lbl(row, theory.name if theory else "No theory open", "h2").pack(side="left")
        if len(self.ws.entries) > 1:
            names = [t.name for t in self.ws.sidebar_theories()]
            Dropdown(row, names, theory.name if theory else names[0], self._change_theory, kind="button",
                     min_chars=10).pack(side="right")
        lbl(right.body, "GLOBAL HISTORY", "eyebrow", T.MUTED).pack(anchor="w")
        row = tk.Frame(right.body, bg=T.WHITE)
        row.pack(fill="x", pady=(10, 0))
        lbl(row, "All activity", "h2").pack(side="left")
        lbl(row, "Across all theories", "small", T.MUTED).pack(side="right", pady=(8, 0))

        cols = tk.Frame(parent, bg=T.BG)
        cols.pack(fill="x", pady=(22, 0))
        cols.grid_columnconfigure((0, 1), weight=1, uniform="h")
        self._versions(cols).grid(row=0, column=0, sticky="new", padx=(0, 12))
        self._activity(cols).grid(row=0, column=1, sticky="new", padx=(12, 0))

    # ------------------------------------------------------------ versions
    def _versions(self, parent):
        card = Card(parent, padx=14, pady=22)
        head = tk.Frame(card.body, bg=T.WHITE)
        head.pack(fill="x", padx=10)
        lbl(head, "Saved versions", "h2").pack(anchor="w")
        lbl(head, f"Newest first · {fmt_long_date(datetime.now().date())} · local time", "small", T.MUTED).pack(anchor="w", pady=(4, 12))
        theory = self.ws.current
        if theory is None:
            lbl(card.body, "Open a theory to see its versions.", "small", T.FAINT).pack(anchor="w", padx=10, pady=10)
            return card
        for row in self.ws.versions(theory):
            box = tk.Frame(card.body, bg=T.BLUE_SOFT if row.is_current else T.WHITE)
            box.pack(fill="x", pady=2)
            inner = tk.Frame(box, bg=box["bg"])
            inner.pack(fill="x", padx=14, pady=14)
            inner.grid_columnconfigure(0, weight=1)
            text = tk.Frame(inner, bg=box["bg"])
            text.grid(row=0, column=0, sticky="ew")
            line = tk.Frame(text, bg=box["bg"])
            line.pack(fill="x")
            lbl(line, f"v{row.number}", "h3", T.BLUE if row.is_current else T.INK).pack(side="left")
            if row.is_current:
                lbl(line, "Current", "small", T.BLUE).pack(side="left", padx=(12, 0), pady=(2, 0))
            lbl(line, fmt_when(row.created_at) if row.created_at.date() != datetime.now().date()
                else fmt_clock(row.created_at), "small", T.MUTED).pack(side="right")
            lbl(text, row.label, "body", wrap=True).pack(fill="x", pady=(8, 4))
            lbl(text, f"{plural(row.facts, 'fact')}  ·  {plural(row.defaults, 'default')}", "small", T.MUTED).pack(anchor="w")
            buttons = tk.Frame(inner, bg=box["bg"])
            buttons.grid(row=1, column=0, sticky="e", pady=(8, 0))
            if not row.is_current:
                Btn(buttons, "Inspect", lambda r=row: self.inspect(r), "secondary", padx=18, pady=7, font="small_bold").pack(side="left")
                Btn(buttons, "Restore", lambda r=row: self.restore(r), "secondary", padx=18, pady=7, font="small_bold").pack(side="left", padx=(8, 0))
            else:
                Btn(buttons, "Inspect", lambda r=row: self.inspect(r), "secondary", padx=18, pady=7, font="small_bold").pack(side="left")
        lbl(card.body, "Restoring creates a new version. Your history stays intact.", "small", T.FAINT,
            wrap=True).pack(fill="x", padx=10, pady=(18, 0))
        return card

    # ------------------------------------------------------------ activity
    def _activity(self, parent):
        card = Card(parent, padx=24, pady=22)
        lbl(card.body, "All activity", "h2").pack(anchor="w", pady=(0, 14))
        filters = tk.Frame(card.body, bg=T.WHITE)
        filters.pack(fill="x", pady=(0, 14))
        filters.grid_columnconfigure((0, 1), weight=1, uniform="f")
        theories = ["All theories"] + self.ws.activity_theory_names()
        if self.filter_theory not in theories:
            self.filter_theory = "All theories"
        Dropdown(filters, theories, self.filter_theory, self._set_theory, kind="button", min_chars=14
                 ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        Dropdown(filters, EVENT_CATEGORIES, self.filter_type, self._set_type, kind="button", min_chars=14
                 ).grid(row=0, column=1, sticky="ew", padx=(8, 0))
        events = self.ws.activity(self.filter_theory, self.filter_type)
        if not events:
            lbl(card.body, "No activity matches these filters.", "small", T.FAINT).pack(anchor="w", pady=14)
        now = datetime.now()
        for event in events[:MAX_EVENTS]:
            sep(card.body).pack(fill="x")
            row = tk.Frame(card.body, bg=T.WHITE)
            row.pack(fill="x", pady=12)
            when = event["when"]
            today = when.date() == now.date()
            lbl(row, fmt_clock(when) if today else ("Yesterday" if (now.date() - when.date()).days == 1
                                                     else f"{when.day} {when.strftime('%b')}"),
                "small" if today else "mono_small", T.MUTED if today else T.FAINT,
                width=9).pack(side="left", anchor="n", pady=(2, 0))
            text = tk.Frame(row, bg=T.WHITE)
            text.pack(side="left", fill="x", expand=True)
            lbl(text, event["title"], "bold", TONE_COLOURS.get(event["tone"], T.INK)).pack(anchor="w")
            detail = event["detail"] + ("" if today else f" · {fmt_clock(when)}")
            lbl(text, detail, "small", T.MUTED, wrap=True).pack(fill="x", pady=(3, 0))
        if len(events) > MAX_EVENTS:
            lbl(card.body, f"Showing the latest {MAX_EVENTS} of {len(events)} events.", "small", T.FAINT).pack(anchor="w", pady=(10, 0))
        sep(card.body).pack(fill="x", pady=(6, 14))
        lbl(card.body, "Includes edits, runs, checks, creations, and deletions.", "small", T.FAINT).pack(anchor="w")
        return card

    # ----------------------------------------------------------- behaviour
    def _set_theory(self, value):
        self.filter_theory = value
        self.render()

    def _set_type(self, value):
        self.filter_type = value
        self.render()

    def _change_theory(self, name):
        for theory in self.ws.entries.values():
            if theory.name == name:
                self.app.open_theory(theory.id)
                return

    def save(self):
        ok, number = self.app.guard(self.ws.save_version)
        if ok:
            self.app.data_changed(rebuild=True)
            self.app.toast(f"Saved as v{number}", "green")

    def restore(self, row):
        if not self.app.confirm("Restore version", f"Restore v{row.number}?\n\nThe current theory is saved as a new "
                                                    "version first, so nothing is lost."):
            return
        ok, label = self.app.guard(self.ws.restore_version, row.version_id)
        if ok:
            self.app.data_changed(rebuild=True)
            self.app.toast(f"Restored {label}", "green")

    def inspect(self, row):
        theory = self.ws.current
        snapshot = row.snapshot
        source = snapshot.theory if snapshot is not None else theory
        domain = sorted(snapshot.domain) if snapshot is not None else self.ws.domain_of(theory)
        interps = sorted(snapshot.interpretations) if snapshot is not None else sorted(self.ws.ts.get_interpretations(theory))
        extensions = len(snapshot.extensions) if snapshot is not None else (
            self.ws.last_result(theory).extension_count if self.ws.last_result(theory) else 0)
        facts = sorted(fmt_formula(f) for f in source.get_facts())
        defaults = sorted(fmt_default(d) for d in source.get_defaults())
        win = tk.Toplevel(self.app)
        win.title(f"Version v{row.number} · {theory.name}")
        win.configure(bg=T.WHITE)
        win.geometry("620x520")
        win.transient(self.app)
        body = tk.Frame(win, bg=T.WHITE)
        body.pack(fill="both", expand=True, padx=26, pady=22)
        lbl(body, f"v{row.number}" + ("  ·  Current" if row.is_current else ""), "h2").pack(anchor="w")
        lbl(body, row.label, "small", T.MUTED).pack(anchor="w", pady=(4, 14))
        text = tk.Text(body, font=T.FONTS["mono"], bg=T.ROW, fg=T.INK, relief="flat", bd=0, padx=16, pady=14,
                       wrap="word", highlightthickness=0)
        text.pack(fill="both", expand=True)
        lines = [f"Domain        {{ {', '.join(domain)} }}", "", f"Facts (W) · {len(facts)}"]
        lines += [f"  {f}" for f in facts] or ["  —"]
        lines += ["", f"Default rules (D) · {len(defaults)}"]
        lines += [f"  {d}" for d in defaults] or ["  —"]
        lines += ["", "Interpretations  " + (", ".join(interps) or "—"), f"Saved extensions {extensions}"]
        text.insert("1.0", "\n".join(lines))
        text.configure(state="disabled")
        Btn(body, "Close", win.destroy, "secondary", pady=9).pack(anchor="e", pady=(14, 0))
