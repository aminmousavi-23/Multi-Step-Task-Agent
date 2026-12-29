# Logging

The application uses Python's standard `logging` package. `configure_logging()` sets a text format and reads the optional
`TASK_AGENT_LOG_LEVEL` environment variable. Provider credentials and raw, unvalidated model responses must not be
written to logs. Provider adapters report failures by exception type at graph boundaries.

