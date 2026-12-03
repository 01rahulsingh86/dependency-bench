from openai import OpenAI
from types import SimpleNamespace


def create_provider(model):

    if model.startswith("claude-"):

        from agents.providers.anthropic_provider import (
            AnthropicProvider
        )

        provider = AnthropicProvider()

    elif model.startswith(("gemini-", "models/gemini-")):

        from agents.providers.gemini_provider import (
            GeminiProvider
        )

        provider = GeminiProvider()

    elif model.startswith("gpt-"):

        return OpenAI(
            timeout=60,
            max_retries=0
        )

    else:

        raise ValueError(
            f"Unsupported model: {model}"
        )

    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=provider
        )
    )
