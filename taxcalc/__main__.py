"""Entry point of ``python -m taxcalc``."""

import sys

from taxcalc.cli import main

if __name__ == "__main__":
    sys.exit(main())
