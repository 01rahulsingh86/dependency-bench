import pytest

from benchmark.dataset import load_tasks, public_view
from agents.symbolic_agent import SymbolicAgent
from agents.symbolic_adapter import SymbolicAdapter
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.unified import evaluate_task


TASKS = load_tasks()


@pytest.mark.parametrize("task_id", sorted(TASKS))
def test_initial_ground_truth(task_id):

    task = TASKS[task_id]

    computed = SymbolicAgent().solve(
        task["initial_state"],
        task["business_rules"]
    )

    assert computed == task["initial_state"]


@pytest.mark.parametrize("task_id", sorted(TASKS))
def test_perturbed_ground_truth(task_id):

    task = TASKS[task_id]

    environment = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        environment,
        task["perturbation"]
    )

    computed = SymbolicAgent().solve(
        environment.snapshot(),
        task["business_rules"]
    )

    assert computed == task["expected_state"]


@pytest.mark.parametrize("task_id", sorted(TASKS))
def test_selective_symbolic_repair(task_id):

    task = TASKS[task_id]

    environment = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        environment,
        task["perturbation"]
    )

    execution = SymbolicAdapter().run(
        environment,
        public_view(task)
    )

    metrics = evaluate_task(
        environment,
        task
    )

    assert execution["status"] == "completed"
    assert metrics["strict_success"]
    assert metrics["trajectory_success"]
    assert metrics["unnecessary_writes"] == 0
    assert metrics["protected_writes"] == 0

    assert metrics["agent_writes"] == len(
        task["affected_nodes"]
    )


@pytest.mark.parametrize("task_id", sorted(TASKS))
def test_noop_fails(task_id):

    task = TASKS[task_id]

    environment = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        environment,
        task["perturbation"]
    )

    metrics = evaluate_task(
        environment,
        task
    )

    assert not metrics["strict_success"]
    assert not metrics["exact_final_state"]
