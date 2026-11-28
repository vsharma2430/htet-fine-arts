"""Compatibility entry point; application modules live in :mod:`src`."""

from src.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
