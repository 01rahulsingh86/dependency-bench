from types import SimpleNamespace

from agents.providers.factory import create_provider

from research_extensions.openai_responses_provider import (
    OpenAIResponsesProvider
)

from research_extensions.gemini_provider_v3 import (
    GeminiProviderV3
)


def create_provider_v3(model):

    if model == "gpt-6.2-sol":

        provider = OpenAIResponsesProvider()

    elif model.startswith(
        ("gemini-", "models/gemini-")
    ):

        provider = GeminiProviderV3()

    else:

        return create_provider(model)

    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=provider
        )
    )
