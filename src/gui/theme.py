"""Colours, fonts and tiny layout constants shared by every screen."""
import sys
import tkinter.font as tkfont

BG = "#F5F6FA"
WHITE = "#FFFFFF"
BORDER = "#E3E6EE"
BORDER_STRONG = "#D3D8E4"
ROW = "#F6F7FB"
INK = "#1B2338"
MUTED = "#6B7385"
FAINT = "#98A0B3"
BLUE = "#2F5BE3"
BLUE_HOVER = "#2449C0"
BLUE_SOFT = "#EDF1FF"
BLUE_BORDER = "#C9D5FA"
BLUE_DISABLED = "#B9C7F4"
GREEN = "#1E7B4F"
GREEN_SOFT = "#EDF7F1"
GREEN_BORDER = "#CBE7D6"
RED = "#B73A3E"
RED_SOFT = "#FDF5F5"
RED_BORDER = "#F1D3D3"
RED_BUTTON = "#BE4343"
AMBER = "#A8620A"
AMBER_SOFT = "#FFF7EA"
AMBER_BORDER = "#F3DDB8"
CODE_BG = "#F4F5F8"

TONES = {  # tone -> (text colour, soft background, border)
    "green": (GREEN, GREEN_SOFT, GREEN_BORDER),
    "red": (RED, RED_SOFT, RED_BORDER),
    "amber": (AMBER, AMBER_SOFT, AMBER_BORDER),
    "blue": (BLUE, BLUE_SOFT, BLUE_BORDER),
}

SIDEBAR_W = 236
TOPBAR_H = 64
PAGE_PAD = 36

FONTS = {}


# Choose the first available font
def _pick(available, candidates, fallback):
    lowered = {name.lower(): name for name in available}
    for name in candidates:
        if name.lower() in lowered:
            return lowered[name.lower()]
    return fallback


# Set up the fonts used by the app
def init_fonts(root):
    """Must be called once after the Tk root exists (needs the font list)."""
    available = set(tkfont.families(root))
    sans = _pick(available, ["Inter", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Roboto",
                             "Noto Sans", "DejaVu Sans", "Arial"], "Helvetica")
    mono = _pick(available, ["JetBrains Mono", "Cascadia Mono", "Consolas", "SF Mono", "Menlo",
                             "DejaVu Sans Mono", "Courier New"], "Courier")
    mac = sys.platform == "darwin"
    base = 12 if mac else 10
    FONTS.update({
        "body": (sans, base),
        "bold": (sans, base, "bold"),
        "small": (sans, base - 1),
        "small_bold": (sans, base - 1, "bold"),
        "eyebrow": (sans, base - 2, "bold"),
        "h1": (sans, base + 14, "bold"),
        "h2": (sans, base + 5, "bold"),
        "h3": (sans, base + 1, "bold"),
        "stat": (sans, base + 12, "bold"),
        "stat_text": (sans, base + 8, "bold"),
        "mono": (mono, base),
        "mono_small": (mono, base - 1),
        "mono_bold": (mono, base, "bold"),
        "logo": (sans, base + 12, "bold"),
        "nav_num": (mono, base - 2),
    })
    return FONTS
