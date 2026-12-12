# constraints/
`lock-py312-linux.txt` = exact versions of every installed package (direct + transitive) when step 1.1 was verified on Linux, Python 3.12.3, 2026-12-12.
Use it to reproduce an environment: `pip install -c constraints/lock-py312-linux.txt -e ".[dev]"`.
Direct dependencies are also pinned with `==` in `pyproject.toml`. Regenerate this file whenever dependencies change (`pip freeze --exclude-editable`).
