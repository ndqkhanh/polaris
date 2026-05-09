"""Allow ``python -m polaris_daemon`` to invoke the CLI."""
from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
