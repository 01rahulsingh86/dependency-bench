from unittest.mock import Mock

from agents.architectural_agent import ArchitecturalAgent
from agents.completion_verifier import CompletionVerifier
from agents.write_guard import WriteGuard

from environments.state import StateEnvironment
from environments.general_events import GeneralEventController

from tests.test_architectural_integration import response


TASK = {
    "task_id": "ARCH-TEST-001",
    "initial_state": {
        "source_value": 100,
        "cap_a": 150,
        "cap_b": 100,
        "record_a": 100,
        "record_b": 100
    },
    "expected_state": {
        "source_value": 150,
        "cap_a": 150,
        "cap_b": 100,
        "record_a": 150,
        "record_b": 100
    },
    "business_rules": {
        "record_a": {
            "op": "min",
            "sources": ["source_value", "cap_a"]
        },
        "record_b": {
            "op": "min",
            "sources": ["source_value", "cap_b"]
        }
    },
    "protected_nodes": [
        "source_value", "cap_a", "cap_b"
    ],
    "affected_nodes": ["record_a"],
    "unchanged_nodes": ["record_b"],
    "perturbation": {
        "key": "source_value",
        "new_value": 150
    }
}


def run_dynamic(architecture, responses):

    initial = TASK["initial_state"].copy()

    initial["record_a"] = -1
    initial["record_b"] = -1

    env = StateEnvironment(initial)

    controller = GeneralEventController(
        TASK,
        threshold=2,
        condition="dynamic"
    )

    agent = ArchitecturalAgent.__new__(
        ArchitecturalAgent
    )

    agent.model = "mock-model"
    agent.architecture = architecture
    agent.max_rounds = len(responses)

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

    result = agent.run(
        env,
        {"business_rules": TASK["business_rules"]},
        event_controller=controller
    )

    return env, controller, result


def test_hybrid_tracks_latest_source():

    env, controller, result = run_dynamic(
        "hybrid",
        [
            response("record_a", 100),
            response("record_b", 100),
            response("record_a", 150),
            response()
        ]
    )

    assert controller.triggered
    assert result["status"] == "completed"
    assert result["rejected_write_count"] == 0

    assert env.snapshot() == TASK["expected_state"]


def test_verifier_rejects_stale_completion():

    env, controller, result = run_dynamic(
        "verified",
        [
            response("record_a", 100),
            response("record_b", 100),
            response(),
            response("record_a", 150),
            response()
        ]
    )

    assert controller.triggered
    assert result["verification_attempts"] == 2

    assert not result["verification_history"][0]["verified"]
    assert result["verification_history"][1]["verified"]

    assert env.snapshot() == TASK["expected_state"]


def test_guard_preserves_valid_descendant():

    env, controller, result = run_dynamic(
        "guarded",
        [
            response("record_a", 100),
            response("record_b", 100),
            response("record_b", 100),
            response("record_a", 150),
            response()
        ]
    )

    assert controller.triggered
    assert result["rejected_write_count"] == 1

    assert result["rejected_writes"][0]["reason"] == (
        "redundant_write"
    )

    assert env.snapshot() == TASK["expected_state"]


def test_guard_rejects_outdated_value():

    env, controller, result = run_dynamic(
        "hybrid",
        [
            response("record_a", 100),
            response("record_b", 100),
            response("record_a", 125),
            response("record_a", 150),
            response()
        ]
    )

    assert result["rejected_write_count"] == 1

    assert result["rejected_writes"][0]["reason"] == (
        "incorrect_value"
    )

    assert env.snapshot() == TASK["expected_state"]


def test_rejected_writes_do_not_trigger_event():

    env, controller, result = run_dynamic(
        "guarded",
        [
            response("record_a", 100),
            response("record_b", 125),
            response()
        ]
    )

    assert not controller.triggered
    assert result["rejected_write_count"] == 1

    assert env.snapshot()["source_value"] == 100
    assert env.snapshot()["record_b"] == -1


def test_hybrid_respects_execution_budget():

    env, controller, result = run_dynamic(
        "hybrid",
        [
            response("record_a", 100),
            response("record_b", 100),
            response(),
            response()
        ]
    )

    assert controller.triggered
    assert result["status"] == "max_rounds_exceeded"
    assert result["verification_attempts"] == 2

    assert env.snapshot()["record_a"] == 100
