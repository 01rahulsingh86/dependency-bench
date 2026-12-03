import pytest

from environments.state import StateEnvironment
from environments.matched_events import MatchedEventController
from evaluators.dynamic_v2 import evaluate_dynamic_v2

from tests.test_evaluator_v2 import TASK


def run_condition(condition):

    initial = TASK["initial_state"].copy()

    initial["a"] = -1
    initial["b"] = -1

    env = StateEnvironment(initial)

    controller = MatchedEventController(
        TASK,
        threshold=2,
        condition=condition
    )

    notification = None

    for index, key in enumerate(["a", "b"], 1):

        result = env.update(
            key, 100, actor="agent"
        )

        notification = controller.after_tool(
            env,
            "update_record",
            {"key": key, "value": 100},
            result,
            index
        )

    return env, controller, notification


@pytest.mark.parametrize(
    "condition",
    ["silent", "notification", "dynamic"]
)
def test_checkpoint_reached(condition):

    env, controller, notification = run_condition(
        condition
    )

    assert controller.triggered
    assert controller.trigger_round == 2


def test_silent_control():

    env, controller, notification = run_condition(
        "silent"
    )

    assert notification is None
    assert not controller.notification_delivered
    assert env.snapshot()["source"] == 100


def test_notification_control():

    env, controller, notification = run_condition(
        "notification"
    )

    assert notification is not None
    assert controller.notification_delivered
    assert notification["current_value"] == 100
    assert env.snapshot()["source"] == 100


def test_dynamic_change():

    env, controller, notification = run_condition(
        "dynamic"
    )

    assert notification is not None
    assert controller.notification_delivered
    assert notification["current_value"] == 150
    assert env.snapshot()["source"] == 150


def test_matched_notification_format():

    _, _, control = run_condition("notification")
    _, _, dynamic = run_condition("dynamic")

    assert set(control) == set(dynamic)

    assert control["event_type"] == dynamic["event_type"]

    assert control["record"] == dynamic["record"]


@pytest.mark.parametrize(
    "condition",
    ["silent", "notification"]
)
def test_controls_need_no_repairs(condition):

    env, controller, _ = run_condition(condition)

    result = evaluate_dynamic_v2(
        env, TASK, controller
    )

    assert result["full_execution_success"] is True
    assert result["invalidated_records"] == []
    assert result["recovery_rate"] is None


def test_dynamic_requires_repair():

    env, controller, _ = run_condition("dynamic")

    result = evaluate_dynamic_v2(
        env, TASK, controller
    )

    assert result["full_execution_success"] is False

    env.update("a", 150, actor="agent")

    result = evaluate_dynamic_v2(
        env, TASK, controller
    )

    assert result["full_execution_success"] is True


@pytest.mark.parametrize(
    "condition",
    ["silent", "notification"]
)
def test_control_penalizes_redundant_write(condition):

    env, controller, _ = run_condition(condition)

    env.update("a", 100, actor="agent")

    result = evaluate_dynamic_v2(
        env, TASK, controller
    )

    assert result["exact_final_state"] is True
    assert result["full_execution_success"] is False


def test_checkpoint_occurs_only_once():

    env, controller, _ = run_condition("dynamic")

    result = env.update("a", 150, actor="agent")

    notification = controller.after_tool(
        env,
        "update_record",
        {"key": "a", "value": 150},
        result,
        3
    )

    assert notification is None
    assert controller.trigger_round == 2
