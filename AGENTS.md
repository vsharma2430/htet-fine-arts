# Agent Instructions

Always use the repository-local `.venv` virtual environment for Python commands in this repository.

- Invoke Python as `.venv/bin/python` (or activate `.venv` before running Python commands).
- Invoke package and test tools through the environment, for example `.venv/bin/python -m pip` and `.venv/bin/python -m pytest`.
- Never use system/global Python or install packages globally.
- If `.venv` is missing, create it with `python3 -m venv .venv`, then use `.venv/bin/python`.
