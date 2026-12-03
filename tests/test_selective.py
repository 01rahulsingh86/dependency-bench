from benchmark.selective_task import (
    generate_selective_task
)

from environments.state import StateEnvironment

from environments.perturbations import (
    apply_perturbation
)

from environments.selective_events import (
    SelectiveEventController
)

from evaluators.selective_metrics import (
    evaluate_selective
)


def prepare():
    task = generate_selective_task()

    env = StateEnvironment(
        task["expected_before"]
    )

    event = apply_perturbation(
        env, task["perturbation"]
    )

    return task, env, event


def test_ground_truth():

    task = generate_selective_task()

    assert len(task["derived_nodes"]) == 12
    assert len(task["affected_nodes"]) == 5
    assert len(task["unchanged_nodes"]) == 7

    assert task["expected_state"]["combined_total"] == 2070

    assert task["expected_state"]["capped_fee"] == 80

    assert task["expected_state"]["reserve"] == 90


def test_selective_oracle():

    task, env, event = prepare()

    for key in task["affected_nodes"]:
        env.update(
            key, task["expected_state"][key]
        )

    score = evaluate_selective(
        env, task, event, "dynamic"
    )

    assert score["strict_success"] is True
    assert score["repair_accuracy"] == 1
    assert score["post_event_writes"] == 5
    assert score["repair_selection_precision"] == 1


def test_full_rebuild_fails():

    task, env, event = prepare()

    for key in task["derived_nodes"]:
        env.update(
            key, task["expected_state"][key]
        )

    score = evaluate_selective(
        env, task, event, "dynamic"
    )

    assert score["end_state_accuracy"] == 1
    assert score["strict_success"] is False

    assert score["unnecessary_post_event_writes"] == 7
    assert score["selective_non_interference"] == 0


def test_capped_fee_rewrite_fails():

    task, env, event = prepare()

    for key in task["affected_nodes"]:
        env.update(
            key, task["expected_state"][key]
        )

    env.update("capped_fee", 80)

    score = evaluate_selective(
        env, task, event, "dynamic"
    )

    assert score["end_state_accuracy"] == 1
    assert score["strict_success"] is False


def test_uniform_delta_fails():

    task, env, event = prepare()

    for key in task["derived_nodes"]:
        env.update(
            key, env.read(key) + 500
        )

    score = evaluate_selective(
        env, task, event, "dynamic"
    )

    assert score["repair_accuracy"] == 0
    assert score["strict_success"] is False


def test_control_boundary():

    task = generate_selective_task()

    env = StateEnvironment(
        task["initial_state"]
    )

    controller = SelectiveEventController(
        task, "control"
    )

    for i, key in enumerate(task["derived_nodes"], 1):

        value = task["expected_before"][key]

        result = env.update(key, value)

        controller.after_tool(
            env,
            "update_record",
            {"key": key, "value": value},
            result,
            i
        )

    assert controller.triggered

    score = evaluate_selective(
        env, task, controller.event, "control"
    )

    assert score["strict_success"] is True
    assert score["post_event_writes"] == 0
