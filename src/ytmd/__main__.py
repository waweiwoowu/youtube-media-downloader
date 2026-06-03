"""Allow ``python -m ytmd`` to run the CLI."""

import sys

from ytmd.cli import main

if __name__ == "__main__":
    sys.exit(main())
