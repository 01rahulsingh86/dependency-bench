import json

from pathlib import Path
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation


ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "tasks" / "finance_001.json") as file:
    task = json.load(file)

environment = StateEnvironment(task["initial_state"])

print("\n=== DEPENDENCYBENCH: PILOT 002 ===")
print(f"\nTask: {task['task_id']}")

print("\nINITIAL STATE:")
print(json.dumps(environment.snapshot(), indent=2))

event = apply_perturbation(
    environment,
    task["perturbation"]
)

print("\nPERTURBATION:")
print(json.dumps(event["result"], indent=2))

print("\nSTATE AFTER PERTURBATION:")
print(json.dumps(environment.snapshot(), indent=2))

print("\nSTALE RECORDS:")

current = environment.snapshot()
expected = task["expected_state"]

stale = []

for key, expected_value in expected.items():
    if current[key] != expected_value:
        stale.append(key)
        print(
            f"  {key}: "
            f"{current[key]} -> {expected_value}"
        )

print("\n=== SUMMARY ===")
print(f"Stale records: {len(stale)}")

assert set(stale) == set(task["affected_nodes"])

for key in task["protected_nodes"]:
    assert current[key] == task["initial_state"][key]

print("Perturbation isolation: PASS")
print("Protected records: PASS")
print("Pilot 002: PASS")

output = {
    "task_id": task["task_id"],
    "event": event,
    "stale_records": stale,
    "history": environment.get_history()
}

results_dir = ROOT / "results"
results_dir.mkdir(exist_ok=True)

with open(results_dir / "pilot_002.json", "w") as file:
    json.dump(output, file, indent=2)

print("\nEvidence saved: results/pilot_002.json")
