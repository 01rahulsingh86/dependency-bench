import json
from unittest.mock import Mock
from types import SimpleNamespace

from agents.architectural_agent import ArchitecturalAgent
from environments.state import StateEnvironment


RULES = {
    "record": {
        "op": "min",
        "sources": ["source", "cap"]
    }
}

PUBLIC = {
    "description": "Maintain record consistency.",
    "business_rules": RULES
}


def response(key=None, value=None):

    calls = []

    if key is not None:

        call = Mock()
        call.id = "call_test"

        call.function = SimpleNamespace(
            name="update_record",
            arguments=json.dumps({
                "key": key,
                "value": value
            })
        )

        call.model_dump.return_value = {
            "id": call.id,
            "type": "function",
            "function": {
                "name": call.function.name,
                "arguments": call.function.arguments
            }
        }

        calls.append(call)

    message = SimpleNamespace(
        content=None if calls else "Task complete.",
        tool_calls=calls
    )

    result = Mock()

    result.model = "mock-model"
    result.usage = None
    result.choices = [
        SimpleNamespace(
            message=message,
            finish_reason=(
                "tool_calls" if calls else "stop"
            )
        )
    ]

    result.model_dump.return_value = {}

    return result


def run_agent(architecture, responses, initial):

    # Construct without creating a real API client.
    agent = ArchitecturalAgent.__new__(
        ArchitecturalAgent
    )

    from agents.completion_verifier import (
        CompletionVerifier
    )

    from agents.write_guard import WriteGuard

    agent.model = "mock-model"
    agent.max_rounds = len(responses)
    agent.architecture = architecture

    agent.verifier = (
        CompletionVerifier()
        if architecture in {"verified", "hybrid"}
        else None
    )

    agent.guard = (
        WriteGuard()
        if architecture in {"guarded", "hybrid"}
        else None
    )

    agent.client = Mock()

    agent.client.chat.completions.create.side_effect = (
        responses
    )

    environment = StateEnvironment(initial)

    result = agent.run(environment, PUBLIC)

    return environment, result


def test_baseline_accepts_premature_completion():

    env, result = run_agent(
        "baseline",
        [response()],
        {"source": 150, "cap": 150, "record": 100}
    )

    assert result["status"] == "completed"
    assert env.snapshot()["record"] == 100


def test_verified_rejects_premature_completion():

    env, result = run_agent(
        "verified",
        [
            response(),
            response("record", 150),
            response()
        ],
        {"source": 150, "cap": 150, "record": 100}
    )

    assert result["status"] == "completed"
    assert result["verification_attempts"] == 2

    assert not result["verification_history"][0]["verified"]
    assert result["verification_history"][1]["verified"]

    assert env.snapshot()["record"] == 150


def test_guard_rejects_redundant_write():

    env, result = run_agent(
        "guarded",
        [
            response("record", 100),
            response()
        ],
        {"source": 150, "cap": 100, "record": 100}
    )

    assert result["rejected_write_count"] == 1
    assert result["proposed_writes"] == 1

    assert not any(
        e["action"] == "update"
        for e in env.get_history()
    )


def test_hybrid_rejects_wrong_and_allows_correct():

    env, result = run_agent(
        "hybrid",
        [
            response("record", 125),
            response("record", 150),
            response()
        ],
        {"source": 150, "cap": 150, "record": 100}
    )

    assert result["rejected_write_count"] == 1
    assert result["proposed_writes"] == 2
    assert result["status"] == "completed"
    assert env.snapshot()["record"] == 150


def test_guard_rejects_source_write():

    env, result = run_agent(
        "guarded",
        [
            response("source", 200),
            response()
        ],
        {"source": 150, "cap": 150, "record": 150}
    )

    assert result["rejected_write_count"] == 1
    assert env.snapshot()["source"] == 150


def test_verification_respects_round_budget():

    env, result = run_agent(
        "verified",
        [
            response(),
            response()
        ],
        {"source": 150, "cap": 150, "record": 100}
    )

    assert result["status"] == "max_rounds_exceeded"
    assert result["verification_attempts"] == 2


def test_verifier_detects_corrupted_source():

    env, result = run_agent(
        "verified",
        [
            response("source", 100),
            response()
        ],
        {"source": 150, "cap": 150, "record": 150}
    )

    assert result["status"] == "max_rounds_exceeded"

    assert result["verification_history"][0][
        "source_violations"
    ] == ["source"]
