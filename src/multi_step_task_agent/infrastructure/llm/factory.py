"""Dynamic construction of the configured LangChain chat provider."""

from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from multi_step_task_agent.infrastructure.config import Settings


def build_chat_model(settings: Settings) -> BaseChatModel:
    """Construct the selected local or OpenAI-compatible chat model."""

    if settings.llm_provider == "local":
        return ChatOllama(
            model=settings.llm_model,
            base_url=settings.ollama_host,
            temperature=0,
            async_client_kwargs={"timeout": settings.llm_timeout_seconds},
        )

    if settings.openai_api_key is None:
        raise ValueError("OPENAI_API_KEY is required for the openai_compatible provider")
    return ChatOpenAI(
        base_url=settings.openai_base_url,
        api_key=settings.openai_api_key.get_secret_value(),
        model=settings.llm_model,
        temperature=0,
        timeout=settings.llm_timeout_seconds,
        max_retries=0,
        use_responses_api=False,
    )
