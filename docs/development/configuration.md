# Configuration

Provider settings are loaded by `multi_step_task_agent.infrastructure.config.Settings` from environment variables and
an optional UTF-8 `.env` file. `.env` is ignored by Git. `LLM_PROVIDER=local` selects Ollama; set
`LLM_PROVIDER=openai_compatible` and `OPENAI_API_KEY` to use an OpenAI-compatible chat endpoint. The deterministic
application tests inject fake chat models and do not require credentials or a running local server.

`LLM_MODEL` selects the model, `OLLAMA_HOST` sets the local server address, and `LLM_TIMEOUT_SECONDS` bounds requests.
`OPENAI_BASE_URL` defaults to `https://api.openai.com/v1`; non-local HTTP endpoints are rejected. API keys use Pydantic
`SecretStr` and are not included in settings representations.

