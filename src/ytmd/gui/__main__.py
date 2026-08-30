"""Allow ``python -m ytmd.gui`` to launch the GUI."""

import sys

from ytmd.gui.app import main

if __name__ == "__main__":
    # Propagate the exit code so the launcher can see EXIT_UPDATE_REQUESTED (42).
    sys.exit(main())
