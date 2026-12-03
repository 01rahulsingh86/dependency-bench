from types import SimpleNamespace

from agents.multiprovider_agent import MultiProviderAgent
from environments.state import StateEnvironment

from tests.test_providers import (
    native_response,
    make_provider
)


def test_partial_execution_preserved(monkeypatch):

    responses = [
        native_response(
            "anthropic",
            calls=[
                ("read_record", {"key": "source"})
            ]
        ),
        RuntimeError("Simulated API connection failure")
    ]

    provider = make_provider(
        "anthropic", responses
    )

    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=provider
        )
    )

    monkeypatch.setattr(
        "agents.multiprovider_agent.create_provider",
        lambda model: client
    )

    agent = MultiProviderAgent(
        model="claude-test",
        architecture="hybrid",
        max_rounds=10
    )

    env = StateEnvironment({
        "source": 150,
        "cap": 150,
        "record": 100
    })

    task = {
        "description": "Maintain consistency.",
        "business_rules": {
            "record": {
                "op": "min",
                "sources": ["source", "cap"]
            }
        }
    }

    result = agent.run(env, task)

    assert result["status"] == "infrastructure_error"

    assert result["infrastructure_error"] is not None

    assert result["tool_calls"] == 1

    assert result["input_tokens"] == 15
    assert result["output_tokens"] == 4

    assert result["resolved_model"] == "claude-test"

    assert any(
        item["type"] == "infrastructure_error"
        for item in result["trace"]
    )

    assert any(
        item["type"] == "tool_call"
        for item in result["trace"]
    )

    assert env.snapshot()["record"] == 100
