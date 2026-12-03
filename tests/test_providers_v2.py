import json
import pytest

from types import SimpleNamespace
from unittest.mock import Mock
from google.genai import types

from agents.providers.anthropic_provider import (
    AnthropicProvider
)
from agents.providers.gemini_provider import (
    GeminiProvider
)
from agents.general_tools import TOOLS
from agents.multiprovider_agent_v2 import MultiProviderAgentV2
from environments.state import StateEnvironment


def native_response(provider, calls=None, text=None,
                    truncated=False):

    calls = calls or []
    response = Mock()
    response.model_dump.return_value = {"mock": True}

    if provider == "anthropic":

        blocks = []

        for index, (name, args) in enumerate(calls):

            block = Mock()
            block.type = "tool_use"
            block.id = f"call_{index}"
            block.name = name
            block.input = args

            block.model_dump.return_value = {
                "type": "tool_use",
                "id": block.id,
                "name": name,
                "input": args
            }

            blocks.append(block)

        if text:

            block = Mock()
            block.type = "text"
            block.text = text

            block.model_dump.return_value = {
                "type": "text",
                "text": text
            }

            blocks.append(block)

        response.content = blocks
        response.model = "claude-test"

        response.stop_reason = (
            "max_tokens" if truncated
            else "tool_use" if calls
            else "end_turn"
        )

        response.usage = SimpleNamespace(
            input_tokens=10,
            output_tokens=4,
            cache_read_input_tokens=2,
            cache_creation_input_tokens=3
        )

    else:

        parts = []

        for index, (name, args) in enumerate(calls):

            part = types.Part.from_function_call(
                name=name,
                args=args
            )

            part.function_call.id = f"call_{index}"
            part.thought_signature = b"test-signature"

            parts.append(part)

        if text:

            parts.append(
                types.Part.from_text(text=text)
            )

        content = types.Content(
            role="model",
            parts=parts
        )

        response.candidates = [
            SimpleNamespace(
                content=content,
                finish_reason=(
                    types.FinishReason.MAX_TOKENS
                    if truncated
                    else types.FinishReason.STOP
                )
            )
        ]

        response.function_calls = [
            p.function_call for p in parts
            if p.function_call
        ]

        response.model_version = "gemini-test"

        response.usage_metadata = SimpleNamespace(
            prompt_token_count=15,
            candidates_token_count=4,
            thoughts_token_count=2
        )

    return response


def make_provider(name, responses):

    cls = (
        AnthropicProvider
        if name == "anthropic"
        else GeminiProvider
    )

    provider = cls.__new__(cls)

    provider.history = []
    provider.cursor = 0
    provider.client = Mock()

    if name == "anthropic":

        provider.client.messages.create.side_effect = (
            responses
        )

    else:

        provider.pending = {}

        provider.client.models.generate_content.side_effect = (
            responses
        )

    return provider


@pytest.mark.parametrize(
    "name", ["anthropic", "gemini"]
)
def test_complete_agent_feedback_loop(name, monkeypatch):

    responses = [
        native_response(
            name,
            calls=[
                ("read_record", {"key": "source"})
            ]
        ),

        native_response(
            name,
            text="Task complete."
        ),

        native_response(
            name,
            calls=[
                (
                    "update_record",
                    {"key": "record", "value": 150}
                )
            ]
        ),

        native_response(
            name,
            text="All records corrected."
        )
    ]

    provider = make_provider(name, responses)

    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=provider
        )
    )

    monkeypatch.setattr(
        "agents.multiprovider_agent_v2.create_provider",
        lambda model: client
    )

    agent = MultiProviderAgentV2(
        model=(
            "claude-test"
            if name == "anthropic"
            else "gemini-test"
        ),
        architecture="hybrid",
        max_rounds=4
    )

    env = StateEnvironment({
        "source": 150,
        "cap": 150,
        "record": 100
    })

    task = {
        "description": "Maintain record consistency.",
        "business_rules": {
            "record": {
                "op": "min",
                "sources": ["source", "cap"]
            }
        }
    }

    result = agent.run(env, task)

    assert result["status"] == "completed"
    assert result["verification_attempts"] == 2
    assert result["rejected_write_count"] == 0
    assert env.snapshot()["record"] == 150

    history = result["verification_history"]

    assert not history[0]["verified"]
    assert history[1]["verified"]

    assert result["input_tokens"] == 60

    expected_output = (
        16 if name == "anthropic" else 24
    )

    assert result["output_tokens"] == expected_output

    # Validate native conversation continuity.
    assert len(provider.history) == 8

    if name == "anthropic":

        assert (
            provider.history[2]["content"][0]
            ["tool_use_id"] == "call_0"
        )

        feedback = json.loads(
            provider.history[4]["content"]
        )

    else:

        assert (
            provider.history[1]
            is responses[0].candidates[0].content
        )

        assert (
            provider.history[1].parts[0]
            .thought_signature == b"test-signature"
        )

        assert (
            provider.history[2].parts[0]
            .function_response.name == "read_record"
        )

        feedback = json.loads(
            provider.history[4].parts[0].text
        )

    assert feedback["inconsistent_records"] == [
        "record"
    ]


@pytest.mark.parametrize(
    "name", ["anthropic", "gemini"]
)
def test_parallel_calls_rejected(name):

    response = native_response(
        name,
        calls=[
            ("read_record", {"key": "source"}),
            ("read_record", {"key": "cap"})
        ]
    )

    provider = make_provider(name, [response])

    result = provider.create(
        model="test-model",
        messages=[
            {"role": "user", "content": "Read records"}
        ],
        tools=TOOLS
    )

    choice = result.choices[0]

    assert choice.finish_reason == (
        "parallel_tool_protocol_violation"
    )

    assert choice.message.tool_calls == []


@pytest.mark.parametrize(
    "name", ["anthropic", "gemini"]
)
def test_truncation_is_not_completion(name):

    response = native_response(
        name,
        calls=[
            ("read_record", {"key": "source"})
        ],
        truncated=True
    )

    provider = make_provider(name, [response])

    result = provider.create(
        model="test-model",
        messages=[
            {"role": "user", "content": "Read records"}
        ],
        tools=TOOLS
    )

    assert result.choices[0].finish_reason == "length"
    assert result.choices[0].message.tool_calls == []
