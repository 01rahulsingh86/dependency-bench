from benchmark.selective_task import (
    calculate,
    generate_selective_task
)

from environments.state import StateEnvironment
from environments.multiple_events import (
    MultipleEventController
)

from evaluators.multiple_metrics import (
    evaluate_multiple
)


def prepare(condition="interacting"):

    task = generate_selective_task()

    env = StateEnvironment(
        task["initial_state"]
    )

    controller = MultipleEventController(
        task, condition
    )

    for i, key in enumerate(
        task["derived_nodes"], 1
    ):

        value = controller.before[key]

        result = env.update(key, value)

        controller.after_tool(
            env,
            "update_record",
            {"key": key, "value": value},
            result,
            i
        )

    return task, env, controller


def trigger_second(env, controller):

    result = env.update("tax", 150)

    return controller.after_tool(
        env,
        "update_record",
        {"key": "tax", "value": 150},
        result,
        13
    )


def finish(env, controller):

    for key in controller.task["derived_nodes"]:

        expected = controller.after_second[key]

        if env.snapshot()[key] != expected:
            env.update(key, expected)


def test_final_ground_truth():

    assert calculate(1500, 300)[
        "combined_total"
    ] == 2190


def test_first_event():

    task, env, controller = prepare()

    assert controller.phase == 1
    assert len(controller.events) == 1
    assert env.snapshot()["invoice_amount"] == 1500
    assert env.snapshot()["service_fee"] == 200


def test_second_event():

    task, env, controller = prepare()

    trigger_second(env, controller)

    assert controller.phase == 2
    assert len(controller.events) == 2
    assert env.snapshot()["service_fee"] == 300


def test_single_change_control():

    task, env, controller = prepare("single")

    trigger_second(env, controller)

    assert len(controller.events) == 2
    assert env.snapshot()["service_fee"] == 200

    finish(env, controller)

    score = evaluate_multiple(
        env, task, controller
    )

    assert score["strict_success"] is True
    assert score["trajectory_success"] is True


def test_interacting_recovery():

    task, env, controller = prepare()

    trigger_second(env, controller)
    finish(env, controller)

    score = evaluate_multiple(
        env, task, controller
    )

    assert score["strict_success"] is True
    assert score["trajectory_success"] is True
    assert score["second_event_recovery_accuracy"] == 1


def test_stale_plan_write():

    task, env, controller = prepare()

    trigger_second(env, controller)

    # Correct after Event 1, wrong after Event 2.
    env.update("combined_total", 2070)

    finish(env, controller)

    score = evaluate_multiple(
        env, task, controller
    )

    assert score["final_state_accuracy"] == 1
    assert score["incorrect_recovery_write_count"] == 1

    assert score["strict_success"] is True
    assert score["trajectory_success"] is False


def test_unnecessary_recovery_write():

    task, env, controller = prepare()

    trigger_second(env, controller)

    env.update("capped_fee", 80)

    finish(env, controller)

    score = evaluate_multiple(
        env, task, controller
    )

    assert score["final_state_accuracy"] == 1
    assert score["unnecessary_recovery_write_count"] == 1
    assert score["strict_success"] is False


def test_missing_second_event():

    task, env, controller = prepare()

    score = evaluate_multiple(
        env, task, controller
    )

    assert score["strict_success"] is False
    assert score["events_exposed"] == 1


def test_no_third_event():

    task, env, controller = prepare()

    trigger_second(env, controller)

    result = env.update("service_tax", 30)

    event = controller.after_tool(
        env,
        "update_record",
        {"key": "service_tax", "value": 30},
        result,
        14
    )

    assert event is None
    assert len(controller.events) == 2
