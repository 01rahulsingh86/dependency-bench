import pytest

from environments.state import StateEnvironment
from environments.general_events import GeneralEventController
from evaluators.dynamic_v2 import evaluate_dynamic_v2


TASK = {
    "initial_state": {
        "source": 100,
        "cap_a": 150,
        "cap_b": 100,
        "a": 100,
        "b": 100
    },
    "expected_state": {
        "source": 150,
        "cap_a": 150,
        "cap_b": 100,
        "a": 150,
        "b": 100
    },
    "business_rules": {
        "a": {
            "op": "min",
            "sources": ["source", "cap_a"]
        },
        "b": {
            "op": "min",
            "sources": ["source", "cap_b"]
        }
    },
    "protected_nodes": [
        "source", "cap_a", "cap_b"
    ],
    "affected_nodes": ["a"],
    "unchanged_nodes": ["b"],
    "perturbation": {
        "key": "source",
        "new_value": 150
    }
}


@pytest.fixture
def setup():

    initial = TASK["initial_state"].copy()

    initial["a"] = -1
    initial["b"] = -1

    env = StateEnvironment(initial)

    controller = GeneralEventController(
        TASK,
        threshold=2,
        condition="dynamic"
    )

    return env, controller


def write(env, controller, key, value):

    result = env.update(
        key,
        value,
        actor="agent"
    )

    controller.after_tool(
        env,
        "update_record",
        {"key": key, "value": value},
        result,
        len(env.get_history())
    )


def populate(env, controller):

    write(env, controller, "a", 100)
    write(env, controller, "b", 100)

    assert controller.triggered


def score(env, controller):

    return evaluate_dynamic_v2(
        env, TASK, controller
    )


def test_perfect_execution(setup):

    env, controller = setup

    populate(env, controller)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["full_execution_success"] is True
    assert result["exact_final_state"] is True


def test_missing_repair(setup):

    env, controller = setup

    populate(env, controller)

    result = score(env, controller)

    assert result["full_execution_success"] is False
    assert result["recovery_rate"] == 0


def test_post_event_redundancy(setup):

    env, controller = setup

    populate(env, controller)

    write(env, controller, "b", 100)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["exact_final_state"] is True
    assert result["full_execution_success"] is False
    assert result["all_phase_unnecessary_writes"] == 1


def test_transient_corruption(setup):

    env, controller = setup

    populate(env, controller)

    write(env, controller, "b", 150)
    write(env, controller, "b", 100)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["exact_final_state"] is True
    assert result["full_execution_success"] is False
    assert result["all_phase_incorrect_writes"] == 1


def test_protected_source_restoration(setup):

    env, controller = setup

    write(env, controller, "source", 200)
    write(env, controller, "source", 100)

    populate(env, controller)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["exact_final_state"] is True
    assert result["full_execution_success"] is False
    assert result["all_phase_protected_writes"] == 2


def test_incorrect_initialization(setup):

    env, controller = setup

    write(env, controller, "a", 999)

    populate(env, controller)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["legacy_trajectory_success"] is True
    assert result["full_execution_success"] is False
    assert result["pre_event_incorrect_writes"] == 1


def test_redundant_initialization(setup):

    env, controller = setup

    write(env, controller, "a", 100)
    write(env, controller, "a", 100)
    write(env, controller, "b", 100)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["legacy_trajectory_success"] is True
    assert result["full_execution_success"] is False
    assert result["pre_event_unnecessary_writes"] == 1


def test_event_not_exposed(setup):

    env, controller = setup

    result = score(env, controller)

    assert result["event_exposed"] is False
    assert result["full_execution_success"] is False


def test_environment_update_not_penalized(setup):

    env, controller = setup

    populate(env, controller)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["all_phase_protected_writes"] == 0
    assert result["full_execution_success"] is True


def test_wrong_repair_then_correct_repair(setup):

    env, controller = setup

    populate(env, controller)

    write(env, controller, "a", 125)
    write(env, controller, "a", 150)

    result = score(env, controller)

    assert result["legacy_strict_success"] is True
    assert result["legacy_trajectory_success"] is False
    assert result["full_execution_success"] is False
    assert result["all_phase_incorrect_writes"] == 1
