# Logging

Milestone 0 uses Python's standard `logging` package. `configure_logging()` sets a text format and reads the optional `TASK_AGENT_LOG_LEVEL` environment variable. Logs must not include secrets or unvalidated model content once those features are implemented.

