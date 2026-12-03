from benchmark.initialization import initialize_dynamic
import pytest

from benchmark.dataset import load_tasks
from environments.state import StateEnvironment
from environments.general_events import (
    GeneralEventController
)
from agents.dynamic_symbolic import (
    DynamicSymbolicAgent
)
from evaluators.dynamic_unified import (
    evaluate_dynamic
)


TASKS = load_tasks()


@pytest.mark.parametrize("task_id", sorted(TASKS))
@pytest.mark.parametrize("condition", [
    "control", "dynamic"
])
@pytest.mark.parametrize("timing", [
    "early", "late"
])
def test_dynamic_recovery(
    task_id,
    condition,
    timing
):

    task = TASKS[task_id]

    initial = initialize_dynamic(task)

    env = StateEnvironment(initial)

    threshold = (
        2 if timing == "early"
        else len(task["business_rules"])
    )

    controller = GeneralEventController(
        task, threshold, condition
    )

    public = {
        "task_id": task_id,
        "business_rules": task["business_rules"]
    }

    execution = DynamicSymbolicAgent().run(
        env,
        public,
        event_controller=controller
    )

    score = evaluate_dynamic(
        env, task, controller
    )

    assert controller.triggered

    assert execution["status"] == "completed"

    assert score["exact_final_state"]

    assert score["strict_success"]

    assert score["trajectory_success"]

    assert score["unnecessary_writes"] == 0

    assert score["protected_writes"] == 0

    assert score["incorrect_writes"] == 0

    if (
        condition == "dynamic"
        and timing == "late"
    ):

        assert score["recovery_rate"] == 1

        assert score["post_event_writes"] == len(
            task["affected_nodes"]
        )
