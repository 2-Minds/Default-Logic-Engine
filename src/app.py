"""Entry point.   From the project root:   python -m src.app      (or:  python src/app.py)"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main():
    try:
        import tkinter  # noqa: F401
    except ImportError:
        sys.exit("Tkinter is not available in this Python installation.\n"
                 "Windows/macOS: reinstall Python from python.org with the 'tcl/tk' option.\n"
                 "Debian/Ubuntu: sudo apt install python3-tk")
    from src.gui.main_window import run
    run()


if __name__ == "__main__":
    main()
