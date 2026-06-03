"""Thin launcher for PyInstaller (and `python scripts/launch_gui.py`).

PyInstaller needs a concrete script entry point; it analyzes this file, follows
the import into the installed `ytmd` package, and bundles everything. Keep it
trivial — all real logic lives in ytmd.gui.main().
"""

from ytmd.gui import main

if __name__ == "__main__":
    main()
