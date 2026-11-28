"""The application window: sidebar, top bar, page host, background tasks and toasts."""
import queue
import threading
import tkinter as tk
import traceback
from datetime import datetime
from tkinter import messagebox

from src.gui import theme as T
from src.gui.controller import Workspace
from src.gui.theme import FONTS
from src.gui.widgets import Link, install_mousewheel, lbl, sep

NAV = [
    ("01", "Theory workspace", "workspace"),
    ("02", "Reasoning results", "results"),
    ("03", "Consequence checker", "consequence"),
    ("04", "Interpretations", "interpretations"),
    ("05", "Extension validator", "validator"),
    ("06", "Active theories", "theories"),
    ("07", "History", "history"),
]


class App(tk.Tk):
    def __init__(self, workspace=None):
        super().__init__()
        self.title("Default Logic Engine")
        self.geometry("1380x880")
        self.minsize(1100, 700)
        self.configure(bg=T.BG)
        T.init_fonts(self)
        self.ws = workspace or Workspace()
        self.busy = False
        self.pages = {}
        self.current_key = None
        self._toast = None
        self._toast_job = None
        self.report_callback_exception = self._on_tk_error

        self._build_shell()
        self._build_pages()
        install_mousewheel(self, lambda: self.pages[self.current_key].scroll if self.current_key else None)
        self.go("workspace")
        self.after(30000, self._tick)
        if self.ws.load_errors:
            self.after(400, lambda: self.toast("Some saved theories could not be loaded: "
                                               + "; ".join(self.ws.load_errors[:2]), "red", 9000))

    # ------------------------------------------------------------- layout
    def _build_shell(self):
        self.sidebar = tk.Frame(self, bg=T.WHITE, width=T.SIDEBAR_W)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Frame(self, width=1, bg=T.BORDER).pack(side="left", fill="y")
        right = tk.Frame(self, bg=T.BG)
        right.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(right, bg=T.WHITE, height=T.TOPBAR_H)
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)
        sep(right).pack(fill="x")
        self.crumb = lbl(self.topbar, "", "small", T.MUTED)
        self.crumb.pack(side="left", padx=(32, 0))
        self.status = lbl(self.topbar, "", "small", T.MUTED)
        self.status.pack(side="right", padx=(18, 32))
        lbl(self.topbar, "FOL", "small_bold", T.BLUE).pack(side="right", padx=(0, 14))
        self.page_host = tk.Frame(right, bg=T.BG)
        self.page_host.pack(fill="both", expand=True)
        self._build_sidebar()

    def _build_sidebar(self):
        for child in self.sidebar.winfo_children():
            child.destroy()
        side = self.sidebar
        logo = tk.Frame(side, bg=T.WHITE)
        logo.pack(fill="x", padx=28, pady=(26, 0))
        lbl(logo, "δ", "logo", T.BLUE).pack(side="left")
        lbl(logo, "default", "h2", T.INK).pack(side="left", padx=(12, 0), pady=(4, 0))
        lbl(side, "LOGIC WORKBENCH", "eyebrow", T.MUTED).pack(anchor="w", padx=28, pady=(12, 34))
        lbl(side, "WORKSPACE", "eyebrow", T.MUTED).pack(anchor="w", padx=28, pady=(0, 10))

        self.nav_rows = {}
        for number, label, key in NAV:
            row = tk.Frame(side, bg=T.WHITE, cursor="hand2")
            row.pack(fill="x", padx=16, pady=1)
            num = tk.Label(row, text=number, font=FONTS["nav_num"], fg=T.FAINT, bg=T.WHITE, cursor="hand2")
            num.pack(side="left", padx=(12, 14), pady=9)
            name = tk.Label(row, text=label, font=FONTS["body"], fg=T.MUTED, bg=T.WHITE, cursor="hand2")
            name.pack(side="left")
            for widget in (row, num, name):
                widget.bind("<Button-1>", lambda e, k=key: self.go(k))
                widget.bind("<Enter>", lambda e, k=key: self._nav_hover(k, True))
                widget.bind("<Leave>", lambda e, k=key: self._nav_hover(k, False))
            self.nav_rows[key] = (row, num, name)

        tk.Frame(side, height=1, bg=T.BORDER).pack(fill="x", padx=16, pady=(22, 18))
        count = len(self.ws.entries)
        lbl(side, f"ACTIVE THEORIES · {count}", "eyebrow", T.MUTED).pack(anchor="w", padx=28, pady=(0, 8))
        current_id = self.ws.store.data.get("current")
        for theory in self.ws.sidebar_theories()[:8]:
            is_current = theory.id == current_id
            row = tk.Frame(side, bg=T.ROW if is_current else T.WHITE, cursor="hand2")
            row.pack(fill="x", padx=16, pady=1)
            name = tk.Label(row, text=theory.name, font=FONTS["body"], anchor="w", cursor="hand2",
                            fg=T.INK if is_current else T.MUTED, bg=T.ROW if is_current else T.WHITE)
            name.pack(fill="x", padx=12, pady=7)
            for widget in (row, name):
                widget.bind("<Button-1>", lambda e, t=theory.id: self.open_theory(t))
        if count > 8:
            lbl(side, f"+ {count - 8} more", "small", T.FAINT).pack(anchor="w", padx=28, pady=(4, 0))
        Link(side, "Manage theories →", lambda: self.go("theories"), font="small_bold").pack(anchor="w", padx=28, pady=(16, 0))

        footer = tk.Frame(side, bg=T.ROW)
        footer.pack(side="bottom", fill="x", padx=16, pady=18)
        lbl(footer, "Local workspace", "small_bold", T.INK, bg=T.ROW).pack(anchor="w", padx=16, pady=(14, 4))
        lbl(footer, "All changes saved", "small", T.FAINT, bg=T.ROW).pack(anchor="w", padx=16)
        lbl(footer, "First-order default logic", "small", T.FAINT, bg=T.ROW).pack(anchor="w", padx=16, pady=(2, 14))
        self._paint_nav()

    def _nav_hover(self, key, inside):
        if key == self.current_key:
            return
        colour = T.ROW if inside else T.WHITE
        for widget in self.nav_rows[key]:
            widget.configure(bg=colour)

    def _paint_nav(self):
        for key, (row, num, name) in self.nav_rows.items():
            active = key == self.current_key
            bg = T.BLUE_SOFT if active else T.WHITE
            row.configure(bg=bg)
            num.configure(bg=bg, fg=T.BLUE if active else T.FAINT)
            name.configure(bg=bg, fg=T.BLUE if active else T.MUTED,
                           font=FONTS["bold"] if active else FONTS["body"])

    def _build_pages(self):
        from src.gui.pages.consequence import ConsequencePage
        from src.gui.pages.history import HistoryPage
        from src.gui.pages.interpretations import InterpretationsPage
        from src.gui.pages.results import ResultsPage
        from src.gui.pages.theories import TheoriesPage
        from src.gui.pages.validator import ValidatorPage
        from src.gui.pages.workspace import WorkspacePage
        for cls in (WorkspacePage, ResultsPage, ConsequencePage, InterpretationsPage,
                    ValidatorPage, TheoriesPage, HistoryPage):
            self.pages[cls.key] = cls(self)

    # --------------------------------------------------------- navigation
    def go(self, key):
        if key not in self.pages:
            return
        if self.current_key:
            self.pages[self.current_key].pack_forget()
        self.current_key = key
        page = self.pages[key]
        page.pack(fill="both", expand=True)
        page.show()
        self._paint_nav()
        self._refresh_chrome()

    def open_theory(self, theory_id):
        self.guard(lambda: self.ws.open_theory(theory_id))
        self.data_changed(rebuild=True)

    def data_changed(self, rebuild=False):
        """Call after the workspace changed. Rebuilds the sidebar and (optionally) the open page."""
        self._build_sidebar()
        self._refresh_chrome()
        if rebuild and self.current_key:
            self.pages[self.current_key].render()

    def _refresh_chrome(self):
        page = self.pages.get(self.current_key)
        self.crumb.configure(text=f"Workspace  /  {page.breadcrumb()}" if page else "Workspace")
        self._set_status()

    def _set_status(self):
        if self.busy:
            self.status.configure(text="Working…", fg=T.BLUE)
            return
        seconds = (datetime.now() - self.ws.last_saved).total_seconds()
        if seconds < 45:
            text = "Saved just now"
        elif seconds < 3600:
            text = f"Saved {int(seconds // 60) or 1} min ago"
        else:
            text = f"Saved at {self.ws.last_saved.strftime('%H:%M')}"
        self.status.configure(text=text, fg=T.MUTED)

    def _tick(self):
        self._set_status()
        self.after(30000, self._tick)

    # ------------------------------------------------- tasks / feedback
    def guard(self, action, *args, **kwargs):
        """Run action; show user errors as a red toast. Returns (ok, value)."""
        try:
            return True, action(*args, **kwargs)
        except ValueError as error:
            self.toast(str(error), "red")
        except Exception as error:
            traceback.print_exc()
            self.toast(f"{type(error).__name__}: {error}", "red", 8000)
        return False, None

    def run_task(self, work, done, label="Working…"):
        """Run `work` in a thread (proof search can be slow); `done(value)` runs in the UI thread."""
        if self.busy:
            self.toast("Still working on the previous request…", "amber")
            return
        self.busy = True
        self._set_status()
        results = queue.Queue()

        def target():
            try:
                results.put((True, work()))
            except BaseException as error:  # reported in the UI thread
                results.put((False, error))

        threading.Thread(target=target, daemon=True).start()

        def poll():
            try:
                ok, value = results.get_nowait()
            except queue.Empty:
                self.after(60, poll)
                return
            self.busy = False
            self.data_changed()
            if ok:
                done(value)
            elif isinstance(value, ValueError):
                self.toast(str(value), "red")
            else:
                traceback.print_exception(type(value), value, value.__traceback__)
                self.toast(f"{type(value).__name__}: {value}", "red", 8000)

        self.after(60, poll)

    def toast(self, message, kind="blue", ms=4200):
        fg, bg, border = T.TONES.get(kind, T.TONES["blue"])
        if self._toast is not None:
            self._toast.destroy()
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast = tk.Label(self, text=message, font=FONTS["body"], fg=fg, bg=bg, padx=18, pady=12,
                               highlightthickness=1, highlightbackground=border, justify="left",
                               wraplength=520, anchor="w")
        self._toast.place(relx=1.0, rely=1.0, x=-28, y=-28, anchor="se")
        self._toast.lift()
        self._toast_job = self.after(ms, self._hide_toast)

    def _hide_toast(self):
        if self._toast is not None:
            self._toast.destroy()
            self._toast = None

    def confirm(self, title, message):
        return messagebox.askyesno(title, message, parent=self)

    def _on_tk_error(self, exc, value, tb):
        traceback.print_exception(exc, value, tb)
        self.toast(f"Unexpected error: {value}", "red", 9000)


def run():
    app = App()
    app.mainloop()
