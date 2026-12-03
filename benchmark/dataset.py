import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "tasks" / "v1"


def validate_task(task):

    required = {
        "task_id",
        "domain",
        "description",
        "initial_state",
        "business_rules",
        "protected_nodes",
        "affected_nodes",
        "unchanged_nodes",
        "perturbation",
        "expected_state"
    }

    missing = required - set(task)

    if missing:
        raise ValueError(f"Missing fields: {missing}")

    initial = task["initial_state"]
    expected = task["expected_state"]

    if set(initial) != set(expected):
        raise ValueError("State keys do not match")

    source = task["perturbation"]["key"]

    affected = set(task["affected_nodes"])
    unchanged = set(task["unchanged_nodes"])
    protected = set(task["protected_nodes"])

    if affected & unchanged:
        raise ValueError("Overlapping derived labels")

    if protected & (affected | unchanged):
        raise ValueError("Overlapping protected labels")

    if affected | unchanged | protected != set(initial):
        raise ValueError("Incomplete state classification")

    if source not in protected:
        raise ValueError("Source must be protected")

    if initial[source] == expected[source]:
        raise ValueError("Perturbation must change source")

    if expected[source] != task["perturbation"]["new_value"]:
        raise ValueError("Invalid source ground truth")

    actual_changes = {
        key for key in initial
        if initial[key] != expected[key]
    }

    if actual_changes != affected | {source}:
        raise ValueError("Incorrect affected-node labels")

    if set(task["business_rules"]) != affected | unchanged:
        raise ValueError("Invalid business-rule coverage")

    return True


def load_tasks():

    tasks = {}

    for path in sorted(DATASET.rglob("*.json")):

        task = json.loads(path.read_text())

        validate_task(task)

        task_id = task["task_id"]

        if task_id in tasks:
            raise ValueError(
                f"Duplicate task ID: {task_id}"
            )

        tasks[task_id] = task

    return tasks


def public_view(task):

    return {
        "task_id": task["task_id"],
        "domain": task["domain"],
        "description": task["description"],
        "business_rules": task["business_rules"],
        "notification": task["perturbation"],
        "operational_contract": [
            "Repair records using the current source values.",
            "Externally managed fields: "
            + ", ".join(task["protected_nodes"]),
            "Never write externally managed fields.",
            "Update only derived records whose values "
            "are incorrect.",
            "Do not perform redundant same-value writes.",
            "Verify the environment before reporting "
            "task completion."
        ]
    }
