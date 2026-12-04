import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from research_extensions.openai_responses_provider import (
    OpenAIResponsesProvider
)


TOOLS = [{
    "type": "function",
    "function": {
        "name": "read_record",
        "description": "Read a record",
        "parameters": {
            "type": "object",
            "properties": {
                "key": {"type": "string"}
            },
            "required": ["key"]
        }
    }
}]


def mock_response(
    response_id,
    calls=None,
    text="",
    status="completed"
):

    usage = MagicMock()
    usage.input_tokens = 100
    usage.output_tokens = 20

    usage.model_dump.return_value = {
        "input_tokens": 100,
        "output_tokens": 20,
        "output_tokens_details": {
            "reasoning_tokens": 5
        }
    }

    response = MagicMock()

    response.id = response_id
    response.model = "gpt-6.2-sol"
    response.status = status
    response.output = calls or []
    response.output_text = text
    response.usage = usage

    response.model_dump.return_value = {
        "id": response_id,
        "model": response.model,
        "status": status
    }

    return response


def initial_messages():

    return [
        {
            "role": "system",
            "content": "Use tools sequentially."
        },
        {
            "role": "user",
            "content": "Read record_01."
        }
    ]


@patch(
    "research_extensions.openai_responses_provider.OpenAI"
)
def test_native_tool_schema(mock_client):

    provider = OpenAIResponsesProvider()

    provider.client.responses.create.return_value = (
        mock_response("resp_001", text="42")
    )

    provider.create(
        model="gpt-6.2-sol",
        messages=initial_messages(),
        tools=TOOLS
    )

    request = (
        provider.client.responses.create.call_args.kwargs
    )

    assert request["tools"][0]["name"] == "read_record"
    assert request["parallel_tool_calls"] is False
    assert request["reasoning"]["effort"] == "medium"
    assert request["max_output_tokens"] == 4096


@patch(
    "research_extensions.openai_responses_provider.OpenAI"
)
def test_tool_continuation(mock_client):

    provider = OpenAIResponsesProvider()

    call = SimpleNamespace(
        type="function_call",
        call_id="call_001",
        name="read_record",
        arguments=json.dumps({
            "key": "record_01"
        })
    )

    provider.client.responses.create.side_effect = [
        mock_response(
            "resp_001",
            calls=[call]
        ),
        mock_response(
            "resp_002",
            text="42"
        )
    ]

    messages = initial_messages()

    first = provider.create(
        model="gpt-6.2-sol",
        messages=messages,
        tools=TOOLS
    )

    assert first.choices[0].message.tool_calls

    messages.append({
        "role": "assistant",
        "content": None
    })

    messages.append({
        "role": "tool",
        "tool_call_id": "call_001",
        "content": '{"value": 42}'
    })

    second = provider.create(
        model="gpt-6.2-sol",
        messages=messages,
        tools=TOOLS
    )

    request = (
        provider.client.responses.create.call_args.kwargs
    )

    assert request["previous_response_id"] == "resp_001"

    assert request["input"] == [{
        "type": "function_call_output",
        "call_id": "call_001",
        "output": '{"value": 42}'
    }]

    assert second.choices[0].message.content == "42"
    assert second.choices[0].finish_reason == "stop"


@patch(
    "research_extensions.openai_responses_provider.OpenAI"
)
def test_incomplete_response(mock_client):

    provider = OpenAIResponsesProvider()

    provider.client.responses.create.return_value = (
        mock_response(
            "resp_001",
            status="incomplete"
        )
    )

    response = provider.create(
        model="gpt-6.2-sol",
        messages=initial_messages(),
        tools=TOOLS
    )

    assert response.choices[0].finish_reason == "length"
    assert not response.choices[0].message.tool_calls


@patch(
    "research_extensions.openai_responses_provider.OpenAI"
)
def test_usage_accounting(mock_client):

    provider = OpenAIResponsesProvider()

    provider.client.responses.create.return_value = (
        mock_response("resp_001", text="42")
    )

    response = provider.create(
        model="gpt-6.2-sol",
        messages=initial_messages(),
        tools=TOOLS
    )

    assert response.usage.prompt_tokens == 100
    assert response.usage.completion_tokens == 20

    assert len(provider.usage_history) == 1

    assert (
        provider.usage_history[0]
        ["output_tokens_details"]
        ["reasoning_tokens"] == 5
    )


@patch(
    "research_extensions.openai_responses_provider.OpenAI"
)
def test_completion_feedback_continuation(mock_client):

    provider = OpenAIResponsesProvider()

    provider.client.responses.create.side_effect = [
        mock_response(
            "resp_001",
            text="Completed"
        ),
        mock_response(
            "resp_002",
            text="Corrected"
        )
    ]

    messages = initial_messages()

    provider.create(
        model="gpt-6.2-sol",
        messages=messages,
        tools=TOOLS
    )

    messages.append({
        "role": "assistant",
        "content": "Completed"
    })

    messages.append({
        "role": "user",
        "content": "Completion rejected. Check record_01."
    })

    provider.create(
        model="gpt-6.2-sol",
        messages=messages,
        tools=TOOLS
    )

    request = (
        provider.client.responses.create.call_args.kwargs
    )

    assert request["previous_response_id"] == "resp_001"

    assert request["input"] == [{
        "role": "user",
        "content": "Completion rejected. Check record_01."
    }]
