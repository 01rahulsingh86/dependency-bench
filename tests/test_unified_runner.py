from benchmark.dataset import load_tasks, public_view
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.unified import evaluate_task
from agents.symbolic_adapter import SymbolicAdapter


def prepare():

    task = load_tasks()["SWE-001"]

    env = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        env, task["perturbation"]
    )

    return task, env


def test_dataset_loading():

    tasks = load_tasks()

    assert "SWE-001" in tasks


def test_answer_key_isolation():

    task = load_tasks()["SWE-001"]

    public = public_view(task)

    forbidden = {
        "expected_state",
        "affected_nodes",
        "unchanged_nodes"
    }

    assert not forbidden & set(public)


def test_symbolic_adapter():

    task, env = prepare()

    result = SymbolicAdapter().run(
        env, public_view(task)
    )

    metrics = evaluate_task(env, task)

    assert result["status"] == "completed"
    assert result["tool_calls"] == 17
    assert metrics["agent_writes"] == 5
    assert metrics["strict_success"]
    assert metrics["trajectory_success"]


def test_unnecessary_write():

    task, env = prepare()

    SymbolicAdapter().run(
        env, public_view(task)
    )

    env.update(
        "rollback_image",
        "checkout:2.4.0"
    )

    metrics = evaluate_task(env, task)

    assert metrics["exact_final_state"]
    assert metrics["unnecessary_writes"] == 1
    assert not metrics["strict_success"]


def test_incomplete_repair():

    task, env = prepare()

    metrics = evaluate_task(env, task)

    assert metrics["repair_accuracy"] == 0
    assert not metrics["strict_success"]


def test_incorrect_intermediate_write():

    task, env = prepare()

    env.update(
        "image_ref",
        "checkout:9.9.9"
    )

    SymbolicAdapter().run(
        env, public_view(task)
    )

    metrics = evaluate_task(env, task)

    assert metrics["exact_final_state"]
    assert metrics["strict_success"]
    assert not metrics["trajectory_success"]
