# Convenience wrapper for Linux/macOS/CI. On Windows use: python scripts/tasks.py <task>
.PHONY: lint format typecheck test check
lint format typecheck test check:
	python scripts/tasks.py $@
