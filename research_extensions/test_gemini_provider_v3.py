from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

@pytest.fixture(autouse=True)
def mock_api_key(monkeypatch):
    monkeypatch.setenv(
        "GEMINI_API_KEY",
        "unit-test-dummy-key"
    )



from research_extensions.gemini_provider_v3 import (
    GeminiProviderV3
)


MESSAGES = [
    {
        "role": "system",
        "content": "Use tools sequentially."
    },
    {
        "role": "user",
        "content": "Read record_01."
    }
]

TOOLS = [{
    "type": "function",
    "function": {
        "name": "read_record",
        "description": "Read a record.",
        "parameters": {
            "type": "object",
            "properties": {
                "key": {"type": "string"}
            },
            "required": ["key"]
        }
    }
}]


@patch(
    "research_extensions.gemini_provider_v3.genai.Client"
)
def test_empty_candidates(mock_client):

    provider = GeminiProviderV3()

    provider.client.models.generate_content.return_value = (
        SimpleNamespace(candidates=[])
    )

    with pytest.raises(
        RuntimeError,
        match="Gemini returned no candidates"
    ):

        provider.create(
            model="gemini-3.8-flash",
            messages=MESSAGES,
            tools=TOOLS
        )


@patch(
    "research_extensions.gemini_provider_v3.genai.Client"
)
def test_nullable_content_parts(mock_client):

    provider = GeminiProviderV3()

    response = MagicMock()

    response.candidates = [
        SimpleNamespace(
            content=SimpleNamespace(parts=None),
            finish_reason="MAX_TOKENS"
        )
    ]

    response.function_calls = []

    response.model_version = "gemini-3.8-flash"

    response.usage_metadata = SimpleNamespace(
        prompt_token_count=100,
        candidates_token_count=0,
        thoughts_token_count=50
    )

    response.model_dump.return_value = {
        "model_version": "gemini-3.8-flash"
    }

    provider.client.models.generate_content.return_value = (
        response
    )

    result = provider.create(
        model="gemini-3.8-flash",
        messages=MESSAGES,
        tools=TOOLS
    )

    assert result.choices[0].finish_reason == "length"
    assert not result.choices[0].message.tool_calls

    assert result.usage.prompt_tokens == 100
    assert result.usage.completion_tokens == 50
