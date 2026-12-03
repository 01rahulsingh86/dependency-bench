import json
from pathlib import Path

from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.metrics import evaluate

from agents.baselines import (
    NoOpAgent,
    ReactiveAgent,
    FullRebuildAgent,
    OracleAgent
)


ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "tasks" / "finance_001.json") as file:
    task = json.load(file)

agents = [
    NoOpAgent(),
    ReactiveAgent(),
    FullRebuildAgent(),
    OracleAgent()
]

results = []

print("\n=== DEPENDENCYBENCH: PILOT 003 ===")

for agent in agents:

    environment = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        environment,
        task["perturbation"]
    )

    agent.run(environment, task)

    metrics = evaluate(environment, task)

    results.append({
        "agent": agent.name,
        "metrics": metrics,
        "final_state": environment.snapshot(),
        "history": environment.get_history()
    })

    print(f"\n--- {agent.name.upper()} ---")

    print(
        f"Repair accuracy: "
        f"{metrics['repair_accuracy']:.0%}"
    )

    print(
        f"Preservation rate: "
        f"{metrics['preservation_rate']:.0%}"
    )

    print(
        f"Non-interference: "
        f"{metrics['non_interference_rate']:.0%}"
    )

    print(
        f"End-state accuracy: "
        f"{metrics['end_state_accuracy']:.0%}"
    )

    print(
        f"Agent writes: "
        f"{metrics['agent_write_count']}"
    )

    print(
        f"Protected writes: "
        f"{metrics['protected_write_count']}"
    )

    print(
        f"Strict success: "
        f"{metrics['strict_success']}"
    )


by_agent = {
    result["agent"]: result["metrics"]
    for result in results
}

assert by_agent["no_op"]["repair_accuracy"] == 0.0
assert by_agent["reactive"]["repair_accuracy"] == 0.4

assert by_agent["full_rebuild"]["end_state_accuracy"] == 1.0
assert by_agent["full_rebuild"]["strict_success"] is False
assert by_agent["full_rebuild"]["protected_write_count"] == 2

assert by_agent["oracle"]["strict_success"] is True
assert by_agent["oracle"]["agent_write_count"] == 5

assert sum(
    result["metrics"]["strict_success"]
    for result in results
) == 1

output = {
    "experiment_id": "PILOT-003",
    "task_id": task["task_id"],
    "results": results
}

results_dir = ROOT / "results"
results_dir.mkdir(exist_ok=True)

with open(results_dir / "pilot_003.json", "w") as file:
    json.dump(output, file, indent=2)

print("\n=== VALIDATION ===")
print("Baseline discrimination: PASS")
print("Final-state evaluation: PASS")
print("Non-interference evaluation: PASS")
print("Oracle reference: PASS")
print("Pilot 003: PASS")
print("\nEvidence saved: results/pilot_003.json")
