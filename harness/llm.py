from __future__ import annotations
from typing import Type
from langchain_core.language_models import BaseChatModel
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from harness.config import ANTHROPIC_MAX_TOKENS, ANTHROPIC_THINKING


def build_llm(provider: str, model: str) -> BaseChatModel:
    """Construct a LangChain chat model for the given provider and model name."""
    match provider:
        case "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=model,
                model_kwargs={"thinking": ANTHROPIC_THINKING},
                streaming=True,
                max_tokens=ANTHROPIC_MAX_TOKENS,
            )
        case "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model, streaming=True)
        case "ollama":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=model,
                base_url="http://localhost:11434/v1",
                api_key="ollama",
                streaming=True,
            )
        case _:
            raise ValueError(f"Unknown provider: {provider!r}. Use anthropic, openai, or ollama.")
        
class LLMFactory():

    # ── Provider / Model defaults ─────────────────────────────────────────────────
    PROVIDER_DEFAULTS: dict[str, Type[BaseChatModel]] = {
        'anthropic': ChatAnthropic,
        'openai': ChatOpenAI,
        'groq': ChatGroq,
        'local': ChatOllama
    }

    @classmethod
    def get_provider():
        




