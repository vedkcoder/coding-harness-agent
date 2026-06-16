from __future__ import annotations
from typing import Type
from harness.config import Settings
from langchain_core.language_models import BaseChatModel
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from harness.exceptions import InvalidProviderException, ProviderModelMismatchException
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

    ALLOWED_MODELS: dict[str, list[str]] = {
        'anthropic': ["claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5"],
        'openai': ["gpt-5.5", "gpt-4o", "gpt-4o-mini"],
        'groq': ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
        'local': [] ### Add later
    }

    @classmethod
    def get_model(cls, provider: str, model: str, settings: Settings):

        provider_lower = provider.lower()
        try:
            if provider_lower not in cls.PROVIDER_DEFAULTS:
                raise InvalidProviderException(provider=provider_lower)

            if model not in cls.ALLOWED_MODELS[provider_lower]:
                raise ProviderModelMismatchException(provider=provider, model=model)

            model_class = cls.PROVIDER_DEFAULTS[provider_lower]
            model_args = {"model": model, "temperature": settings.temperature}
            

            if provider_lower == 'anthropic':
                model_args['anthropic_api_key'] = settings.anthropic_api_key
            
            elif provider_lower == 'openai':
                model_args['openai_api_key'] = settings.openai_api_key
            
            else:
                model_args['groq_api_key'] = settings.groq_api_key

        except InvalidProviderException:
            raise

        except ProviderModelMismatchException:
            raise

        except Exception as e:
            print(e)
            raise

        return model_class(**model_args)
        




