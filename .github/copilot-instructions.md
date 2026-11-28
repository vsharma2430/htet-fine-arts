# Python environment

- For every AI-assisted task in this repository, use the repository-local virtual environment at `.venv`.
- Run Python, pip, pytest, linters, and other Python tools through `.venv/bin/python` or the executables in `.venv/bin/`.
- Do not use system Python, a global virtual environment, or install Python packages globally.
- Prefer commands such as `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python -m pytest`.
- If `.venv` does not exist, create it first using `python3 -m venv .venv`, then use `.venv/bin/python`.
