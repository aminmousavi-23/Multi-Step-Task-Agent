# Troubleshooting

## Dependency installation fails

Confirm that Python 3.14+ and `uv` are available, then run `uv sync --dev` from the repository root.

## Tests are not discovered

Run `uv run pytest` from the repository root. The test path and source path are configured in `pyproject.toml`.

