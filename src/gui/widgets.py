"""Small flat, design-matched widgets built on plain Tk (no extra packages)."""
import re
import sys
import tkinter as tk

from src.gui import theme as T
from src.gui.theme import FONTS


def lbl(parent, text="", font="body", fg=T.INK, bg=None, wrap=False, anchor="w",
        justify="left", **options):
    """Label with theme fonts. Pass wrap=True only for labels packed with fill='x'."""
    widget = tk.Label(parent, text=text, font=FONTS[font], fg=fg, bg=bg or parent["bg"],
                      anchor=anchor, justify=justify, **options)
    if wrap:
        widget.bind("<Configure>", lambda e, w=widget: w.configure(wraplength=max(e.width - 4, 60)))
    return widget


def sep(parent, color=T.BORDER, bg=None):
    return tk.Frame(parent, height=1, bg=color)


def pill(parent, text, tone="blue", font="small_bold"):
    fg, soft, _border = T.TONES[tone]
    return tk.Label(parent, text=text, font=FONTS[font], fg=fg, bg=soft, padx=8, pady=2)


class Card(tk.Frame):
    """White panel with a hairline border. Put content into `.body`."""

    def __init__(self, parent, bg=T.WHITE, border=T.BORDER, padx=24, pady=20):
        super().__init__(parent, bg=bg, highlightthickness=1, highlightbackground=border,
                         highlightcolor=border)
        self.body = tk.Frame(self, bg=bg)
        self.body.pack(fill="both", expand=True, padx=padx, pady=pady)


class Btn(tk.Label):
    STYLES = {
        "primary": dict(bg=T.BLUE, fg=T.WHITE, hover=T.BLUE_HOVER, border=T.BLUE,
                        off_bg=T.BLUE_DISABLED, off_fg=T.WHITE, off_border=T.BLUE_DISABLED),
        "secondary": dict(bg=T.WHITE, fg=T.BLUE, hover=T.BLUE_SOFT, border=T.BORDER_STRONG,
                          off_bg=T.WHITE, off_fg=T.FAINT, off_border=T.BORDER),
        "danger": dict(bg=T.RED_BUTTON, fg=T.WHITE, hover="#A53636", border=T.RED_BUTTON,
                       off_bg="#E3B5B5", off_fg=T.WHITE, off_border="#E3B5B5"),
        "soft": dict(bg=T.BLUE_SOFT, fg=T.BLUE, hover="#E0E7FF", border=T.BLUE_BORDER,
                     off_bg=T.BLUE_SOFT, off_fg=T.FAINT, off_border=T.BORDER),
        "dangerlink": dict(bg=T.WHITE, fg=T.RED, hover=T.RED_SOFT, border=T.BORDER,
                           off_bg=T.WHITE, off_fg=T.FAINT, off_border=T.BORDER),
        "plain": dict(bg=T.WHITE, fg=T.INK, hover=T.ROW, border=T.BORDER_STRONG,
                      off_bg=T.WHITE, off_fg=T.FAINT, off_border=T.BORDER),
    }

    def __init__(self, parent, text, command=None, kind="primary", padx=18, pady=9, font="bold"):
        self.style = self.STYLES[kind]
        super().__init__(parent, text=text, font=FONTS[font], fg=self.style["fg"],
                         bg=self.style["bg"], padx=padx, pady=pady, cursor="hand2",
                         highlightthickness=1, highlightbackground=self.style["border"],
                         highlightcolor=self.style["border"])
        self.command = command
        self.enabled = True
        self.bind("<Enter>", lambda e: self._paint(hover=True))
        self.bind("<Leave>", lambda e: self._paint())
        self.bind("<Button-1>", self._click)

    def _paint(self, hover=False):
        s = self.style
        if not self.enabled:
            self.configure(bg=s["off_bg"], fg=s["off_fg"], highlightbackground=s["off_border"],
                           cursor="arrow")
        else:
            self.configure(bg=s["hover"] if hover else s["bg"], fg=s["fg"],
                           highlightbackground=s["border"], cursor="hand2")

    def _click(self, _event):
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        self._paint()

    def set_text(self, text):
        self.configure(text=text)


class Link(tk.Label):
    def __init__(self, parent, text, command=None, fg=T.BLUE, font="small_bold", bg=None):
        super().__init__(parent, text=text, font=FONTS[font], fg=fg, bg=bg or parent["bg"],
                         cursor="hand2")
        self._fg = fg
        self.command = command
        self.bind("<Button-1>", lambda e: self.command() if self.command else None)
        self.bind("<Enter>", lambda e: self.configure(fg=T.BLUE_HOVER if fg == T.BLUE else fg))
        self.bind("<Leave>", lambda e: self.configure(fg=self._fg))


class Field(tk.Frame):
    """Single-line input with border states (normal / focus / error) and a placeholder."""

    def __init__(self, parent, placeholder="", font="mono", on_change=None, on_submit=None,
                 bg=T.WHITE, padx=12, pady=9):
        super().__init__(parent, bg=bg, highlightthickness=1, highlightbackground=T.BORDER_STRONG,
                         highlightcolor=T.BORDER_STRONG)
        self._bg = bg
        self.placeholder = placeholder
        self._ph = False
        self._error = False
        self._focus = False
        self._suspend = False
        self._on_change = on_change
        self.var = tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.var, font=FONTS[font], relief="flat", bd=0,
                              bg=bg, fg=T.INK, insertbackground=T.INK, highlightthickness=0,
                              selectbackground=T.BLUE_BORDER, selectforeground=T.INK, disabledbackground=bg,
                              disabledforeground=T.MUTED)
        self.entry.pack(fill="x", padx=padx, pady=pady)
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        if on_submit:
            self.entry.bind("<Return>", lambda e: on_submit())
        self.var.trace_add("write", self._changed)
        self._show_placeholder()

    # --- placeholder handling
    def _show_placeholder(self):
        if self.placeholder and not self.var.get():
            self._suspend = True
            self.var.set(self.placeholder)
            self._suspend = False
            self.entry.configure(fg=T.FAINT)
            self._ph = True

    def _focus_in(self, _event):
        self._focus = True
        if self._ph:
            self._suspend = True
            self.var.set("")
            self._suspend = False
            self.entry.configure(fg=T.INK)
            self._ph = False
        self._paint()

    def _focus_out(self, _event):
        self._focus = False
        self._show_placeholder()
        self._paint()

    def _changed(self, *_):
        if not self._suspend and self._on_change:
            self._on_change()

    def _paint(self):
        if self._error:
            self.configure(highlightbackground=T.RED, highlightcolor=T.RED)
            self.entry.configure(bg=T.RED_SOFT)
            self.configure(bg=T.RED_SOFT)
        else:
            colour = T.BLUE if self._focus else T.BORDER_STRONG
            self.configure(highlightbackground=colour, highlightcolor=colour, bg=self._bg)
            self.entry.configure(bg=self._bg)

    # --- public API
    def get(self):
        return "" if self._ph else self.var.get()

    def set(self, text):
        self._suspend = True
        self._ph = False
        self.entry.configure(fg=T.INK)
        self.var.set(text)
        self._suspend = False
        if not text and not self._focus:
            self._show_placeholder()
        if self._on_change:
            self._on_change()

    def set_error(self, error):
        self._error = bool(error)
        self._paint()

    def focus(self):
        self.entry.focus_set()

    def set_enabled(self, enabled):
        self.entry.configure(state="normal" if enabled else "disabled")


class Dropdown(tk.Frame):
    """Click-to-open menu. kind='field' looks like an input, 'button' like an outlined button."""

    def __init__(self, parent, values, value=None, command=None, kind="field", font="body",
                 min_chars=12, bg=T.WHITE):
        colour = T.BORDER_STRONG
        super().__init__(parent, bg=bg, highlightthickness=1, highlightbackground=colour,
                         highlightcolor=colour, cursor="hand2")
        self.values = list(values)
        self.value = value if value is not None else (self.values[0] if self.values else "")
        self.command = command
        self.kind = kind
        fg = T.BLUE if kind == "button" else T.INK
        self._text = tk.Label(self, text=self.value, font=FONTS[font if kind == "field" else "small_bold"],
                              fg=fg, bg=bg, anchor="w" if kind == "field" else "center",
                              padx=12, pady=8, width=min_chars, cursor="hand2")
        self._arrow = tk.Label(self, text="▾", font=FONTS["small"], fg=T.BLUE if kind == "button" else T.MUTED,
                               bg=bg, padx=8, cursor="hand2")
        self._text.pack(side="left", fill="x", expand=True)
        self._arrow.pack(side="right")
        for widget in (self, self._text, self._arrow):
            widget.bind("<Button-1>", self._open)

    def set_values(self, values, value=None):
        self.values = list(values)
        self.value = value if value is not None else (self.values[0] if self.values else "")
        self._text.configure(text=self.value)

    def _open(self, _event=None):
        if not self.values:
            return
        menu = tk.Menu(self, tearoff=0, font=FONTS["body"])
        for value in self.values:
            menu.add_command(label=value, command=lambda v=value: self.select(v))
        try:
            menu.tk_popup(self.winfo_rootx(), self.winfo_rooty() + self.winfo_height())
        finally:
            menu.grab_release()

    def select(self, value):
        self.value = value
        self._text.configure(text=value)
        if self.command:
            self.command(value)


class ScrollFrame(tk.Frame):
    """Vertically scrollable area; put content into `.inner`."""

    def __init__(self, parent, bg=T.BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.vbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._window, width=e.width))

    def scroll(self, steps):
        if self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(steps, "units")

    def to_top(self):
        self.canvas.yview_moveto(0)


def install_mousewheel(root, get_scrollframe):
    """One global wheel handler that scrolls whichever page is visible."""

    def target(event):
        if isinstance(event.widget, tk.Text):
            return None
        return get_scrollframe()

    def on_wheel(event):
        frame = target(event)
        if frame is None:
            return
        if sys.platform == "darwin":
            steps = -int(event.delta)
        else:
            steps = -int(event.delta / 120) or (-1 if event.delta > 0 else 1)
        frame.scroll(steps)

    def on_linux(direction):
        def handler(event):
            frame = target(event)
            if frame is not None:
                frame.scroll(direction * 2)
        return handler

    root.bind_all("<MouseWheel>", on_wheel)
    root.bind_all("<Button-4>", on_linux(-1))
    root.bind_all("<Button-5>", on_linux(1))


PY_KEYWORDS = ("def", "return", "if", "elif", "else", "in", "and", "or", "not", "for", "while",
               "lambda", "True", "False", "None", "import", "from", "is", "pass")


class CodeEditor(tk.Frame):
    """Monospace editor with a line-number gutter and light Python highlighting."""

    def __init__(self, parent, height=7):
        super().__init__(parent, bg=T.CODE_BG, highlightthickness=1, highlightbackground=T.BORDER)
        self.gutter = tk.Text(self, width=3, height=height, font=FONTS["mono"], bg=T.CODE_BG, fg=T.FAINT,
                              relief="flat", bd=0, highlightthickness=0, padx=10, pady=12,
                              state="disabled", takefocus=0, cursor="arrow")
        self.text = tk.Text(self, height=height, font=FONTS["mono"], bg=T.CODE_BG, fg=T.INK, relief="flat",
                            bd=0, highlightthickness=0, padx=6, pady=12, wrap="none", undo=True,
                            insertbackground=T.INK, selectbackground=T.BLUE_BORDER, tabs=("1c",))
        self.gutter.tag_configure("right", justify="right")
        self.gutter.pack(side="left", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.configure(yscrollcommand=lambda first, last: self.gutter.yview_moveto(first))
        self.text.tag_configure("kw", foreground=T.BLUE)
        self.text.tag_configure("str", foreground=T.GREEN)
        self.text.tag_configure("com", foreground=T.FAINT)
        self.text.bind("<KeyRelease>", lambda e: self._refresh())
        self.text.bind("<Tab>", self._tab)
        self._on_change = None

    def _tab(self, _event):
        self.text.insert("insert", "    ")
        return "break"

    def _refresh(self):
        lines = int(self.text.index("end-1c").split(".")[0])
        self.gutter.configure(state="normal")
        self.gutter.delete("1.0", "end")
        self.gutter.insert("1.0", "\n".join(str(i) for i in range(1, lines + 1)), "right")
        self.gutter.configure(state="disabled")
        self._highlight()
        if self._on_change:
            self._on_change()

    def _highlight(self):
        source = self.text.get("1.0", "end-1c")
        for tag in ("kw", "str", "com"):
            self.text.tag_remove(tag, "1.0", "end")
        for match in re.finditer(r"#.*|\"[^\"\n]*\"|'[^'\n]*'|\b(?:%s)\b" % "|".join(PY_KEYWORDS), source):
            token = match.group(0)
            tag = "com" if token.startswith("#") else "str" if token[0] in "\"'" else "kw"
            self.text.tag_add(tag, f"1.0+{match.start()}c", f"1.0+{match.end()}c")

    def get(self):
        return self.text.get("1.0", "end-1c")

    def set(self, source):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", source)
        self._refresh()

    def on_change(self, callback):
        self._on_change = callback
