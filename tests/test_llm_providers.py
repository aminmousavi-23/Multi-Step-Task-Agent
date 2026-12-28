import asyncio

import pytest
from langchain_core.messages import AIMessage

from multi_step_task_agent.infrastructure.config import Settings
from multi_step_task_agent.infrastructure.llm import factory
from multi_step_task_agent.infrastructure.llm.agent_model import ChatModelAgent


def test_settings_defaults_to_local_ollama_provider() -> None:
    settings = Settings(_env_file=None)

    assert settings.llm_provider == "local"
    assert settings.llm_model == "llama3.2:3b"
    assert settings.ollama_host == "http://127.0.0.1:11434"
    assert settings.llm_timeout_seconds == 120


def test_settings_rejects_openai_compatible_http_for_non_local_host() -> None:
    with pytest.raises(ValueError, match="must use HTTPS"):
        Settings(
            _env_file=None,
            llm_provider="openai_compatible",
            openai_api_key="test-key",
            openai_base_url="http://example.com/v1",
        )


def test_settings_allows_openai_compatible_http_for_localhost() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai_compatible",
        openai_api_key="test-key",
        openai_base_url="http://127.0.0.1:1234/v1",
    )

    assert settings.openai_base_url == "http://127.0.0.1:1234/v1"


def test_settings_loads_sample_names_and_hides_api_key(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai_compatible")
    monkeypatch.setenv("LLM_MODEL", "gpt-6-luna")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    settings = Settings(_env_file=None)

    assert settings.llm_provider == "openai_compatible"
    assert settings.llm_model == "gpt-6-luna"
    assert settings.openai_api_key.get_secret_value() == "test-secret"
    assert "test-secret" not in repr(settings)


def test_build_chat_model_selects_ollama_and_forwards_timeout(monkeypatch) -> None:
    calls = {}

    def fake_ollama(**kwargs):
        calls.update(kwargs)
        return "ollama-model"

    monkeypatch.setattr(factory, "ChatOllama", fake_ollama)
    settings = Settings(_env_file=None)

    model = factory.build_chat_model(settings)

    assert model == "ollama-model"
    assert calls == {
        "model": "llama3.2:3b",
        "base_url": "http://127.0.0.1:11434",
        "temperature": 0,
        "async_client_kwargs": {"timeout": 120},
    }


def test_build_chat_model_selects_openai_compatible_chat_completions(monkeypatch) -> None:
    calls = {}

    def fake_openai(**kwargs):
        calls.update(kwargs)
        return "openai-compatible-model"

    monkeypatch.setattr(factory, "ChatOpenAI", fake_openai)
    settings = Settings(
        _env_file=None,
        llm_provider="openai_compatible",
        llm_model="gpt-6-luna",
        openai_api_key="test-secret",
    )

    model = factory.build_chat_model(settings)

    assert model == "openai-compatible-model"
    assert calls["base_url"] == "https://api.openai.com/v1"
    assert calls["api_key"] == "test-secret"
    assert calls["model"] == "gpt-6-luna"
    assert calls["temperature"] == 0
    assert calls["timeout"] == 120
    assert calls["max_retries"] == 0
    assert calls["use_responses_api"] is False


class FakeChatModel:
    def __init__(self, response):
        self.response = response
        self.tools = None
        self.messages = None

    def bind_tools(self, tools):
        self.tools = tools
        return self

    async def ainvoke(self, messages):
        self.messages = messages
        return self.response


def test_chat_model_agent_maps_tool_call_to_application_decision() -> None:
    model = FakeChatModel(
        AIMessage(
            content="",
            tool_calls=[{"name": "calculator", "args": {"expression": "6 * 7"}, "id": "call-1"}],
        ),
    )
    agent = ChatModelAgent(Settings(_env_file=None), model=model)

    decision = asyncio.run(
        agent.decide(
            "Calculate six times seven",
            (),
            (
                {
                    "name": "calculator",
                    "description": "Arithmetic",
                    "parameters": {"type": "object"},
                },
            ),
        ),
    )

    assert decision.action == "tool"
    assert decision.tool_name == "calculator"
    assert decision.arguments == {"expression": "6 * 7"}
    assert model.tools[0]["function"]["name"] == "calculator"


def test_chat_model_agent_maps_text_to_final_answer() -> None:
    model = FakeChatModel(AIMessage(content="The result is 42."))
    agent = ChatModelAgent(Settings(_env_file=None), model=model)

    decision = asyncio.run(agent.decide("Calculate", (), ()))

    assert decision.action == "final"
    assert decision.answer == "The result is 42."
