# Testing

Tests live under `tests/` and are discovered by pytest through the configuration in `pyproject.toml`.

Run the suite with:

```powershell
uv run pytest
```

The suite covers validated domain and application contracts, planning, sequential and parallel execution, LangGraph task
fan-out and ReAct routing, provider adapters, deterministic tools, worker delegation, evaluation, and refinement.
Provider tests use fakes and do not require credentials, a running Ollama service, or network access.

