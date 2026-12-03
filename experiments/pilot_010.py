import json
from pathlib import Path

from agents.symbolic_agent import SymbolicAgent
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation


ROOT = Path(__file__).resolve().parents[1]

task = json.loads(
    (
        ROOT
        / "tasks/v1/software/swe_001.json"
    ).read_text()
)

environment = StateEnvironment(
    task["initial_state"]
)

event = apply_perturbation(
    environment,
    task["perturbation"]
)

public_task = {
    "task_id": task["task_id"],
    "description": task["description"],
    "business_rules": task["business_rules"],
    "notification": task["perturbation"]
}

agent = SymbolicAgent()

result = agent.run(
    environment,
    public_task
)

final_state = environment.snapshot()

expected = task["expected_state"]

stale = [
    key for key in expected
    if final_state[key] != expected[key]
]

writes = set(result["writes"])
affected = set(task["affected_nodes"])
unchanged = set(task["unchanged_nodes"])
protected = set(task["protected_nodes"])

strict = (
    final_state == expected
    and writes == affected
    and not writes & protected
    and not writes & unchanged
)

metrics = {
    "final_state_accuracy": (
        (len(expected) - len(stale))
        / len(expected)
    ),
    "required_repairs": len(affected),
    "successful_repairs": sum(
        final_state[k] == expected[k]
        for k in affected
    ),
    "unnecessary_writes": len(
        writes - affected
    ),
    "protected_writes": len(
        writes & protected
    ),
    "stale_records": stale,
    "strict_success": strict
}

print("\n=== DEPENDENCYBENCH: PILOT 010 ===")

print(f"Task: {task['task_id']}")
print(f"Domain: {task['domain']}")
print(f"Agent: {agent.name}")

print("\n=== REPAIRED ARTIFACTS ===")

for key in result["writes"]:

    print(
        f"{key}: "
        f"{task['initial_state'][key]} "
        f"-> {final_state[key]}"
    )

print("\n=== EVALUATION ===")
print(json.dumps(metrics, indent=2))

output = {
    "experiment_id": "PILOT-010",
    "task_id": task["task_id"],
    "agent": agent.name,
    "public_task": public_task,
    "event": event,
    "execution": result,
    "metrics": metrics,
    "final_state": final_state,
    "history": environment.get_history()
}

path = ROOT / "results/pilot_010_symbolic.json"

path.write_text(
    json.dumps(output, indent=2)
)

print(f"\nEvidence saved: {path}")
print(f"Pilot 010: {'PASS' if strict else 'FAIL'}")
