# ADR-0005: Dynamic chat provider adapters and settings

- Status: Accepted
- Date: 2026-12-28

## Context

Milestone 5 established a provider-neutral `AgentModel` port and an application-controlled tool registry. Milestone 6
adds the first live provider while preserving deterministic tests and the application's authority over tool execution.

## Decision

Implement a LangChain chat model factory in `infrastructure/llm`. Select `ChatOllama` for local mode and `ChatOpenAI`
for OpenAI-compatible mode, with `use_responses_api=False` to use chat completions as in the provider configuration
sample. Adapt tool calls into the existing Pydantic `AgentDecision`; keep actual tool execution in the application tool
registry. Load provider, endpoint, timeout, and credentials through Pydantic Settings from environment variables and an
optional ignored `.env` file. Remote OpenAI-compatible endpoints must use HTTPS; localhost may use HTTP.

## Consequences

The local provider does not require an API key. OpenAI-compatible calls require `OPENAI_API_KEY`. Provider failures
remain outside domain state; the ReAct graph converts failures into a terminal model-decision error. Tests inject fake
chat models without network access or credentials.
