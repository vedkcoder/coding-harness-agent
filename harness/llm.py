from __future__ import annotations
from typing import Type
from harness.config import Settings
from langchain_core.language_models import BaseChatModel
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from harness.exceptions import InvalidProviderException, ProviderModelMismatchException


class LLMFactory:
    # ── Provider / Model defaults ─────────────────────────────────────────────────
    PROVIDER_DEFAULTS: dict[str, Type[BaseChatModel]] = {
        "anthropic": ChatAnthropic,
        "openai": ChatOpenAI,
        "groq": ChatGroq,
        "local": ChatOllama,
    }

    # ──── Model Mapping ────────────────
    ALLOWED_MODELS: dict[str, list[str]] = {
        "anthropic": ["claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5"],
        "openai": ["gpt-5.5", "gpt-4o", "gpt-4o-mini"],
        "groq": ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
        "local": [],  ### Add later
    }

    @classmethod
    def get_model(cls, provider: str, model: str, settings: Settings):
        ### LLM Provider factory builder method

        provider_lower = provider.lower()
        try:
            if provider_lower not in cls.PROVIDER_DEFAULTS:
                raise InvalidProviderException(provider=provider_lower)

            if model not in cls.ALLOWED_MODELS[provider_lower]:
                raise ProviderModelMismatchException(provider=provider, model=model)

            model_class = cls.PROVIDER_DEFAULTS[provider_lower]
            model_args = {"model": model, "temperature": settings.temperature}

            if provider_lower == "anthropic":
                model_args["anthropic_api_key"] = settings.anthropic_api_key

            elif provider_lower == "openai":
                model_args["openai_api_key"] = settings.openai_api_key

            else:
                model_args["groq_api_key"] = settings.groq_api_key

        except InvalidProviderException:
            raise
        except ProviderModelMismatchException:
            raise
        except Exception as e:
            print(e)
            raise

        return model_class(**model_args)
