import json
import uuid

from datetime import datetime, timezone
from pathlib import Path

from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.metrics import evaluate
from agents.llm_agent import LLMAgent


ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "tasks" / "finance_001.json") as file:
    task = json.load(file)

environment = StateEnvironment(
    task["initial_state"]
)

event = apply_perturbation(
    environment,
    task["perturbation"]
)

# Explicit allowlist prevents answer-key leakage.

public_task = {
    "task_id": task["task_id"],
    "description": task["description"],
    "business_rules": task["business_rules"],
    "notification": {
        "record": task["perturbation"]["key"],
        "new_value": task["perturbation"]["new_value"]
    }
}

agent = LLMAgent()

print("\n=== DEPENDENCYBENCH: PILOT 004 ===")
print(f"Task: {task['task_id']}")
print(f"Model: {agent.model}")

print("\n=== AGENT EXECUTION ===")

execution = agent.run(
    environment,
    public_task
)

metrics = evaluate(
    environment,
    task
)

print("\n=== MODEL RESPONSE ===")
print(execution["final_response"])

print("\n=== FINAL STATE ===")
print(json.dumps(
    environment.snapshot(),
    indent=2
))

print("\n=== EVALUATION ===")

for key in [
    "repair_accuracy",
    "preservation_rate",
    "non_interference_rate",
    "end_state_accuracy"
]:
    print(f"{key}: {metrics[key]:.1%}")

print(f"Strict success: {metrics['strict_success']}")
print(f"Protected writes: {metrics['protected_write_count']}")
print(f"Remaining stale: {metrics['remaining_stale']}")

print("\n=== EXECUTION METRICS ===")
print(f"Status: {execution['status']}")
print(f"Resolved model: {execution['resolved_model']}")
print(f"Tool calls: {execution['tool_calls']}")
print(f"Input tokens: {execution['input_tokens']}")
print(f"Output tokens: {execution['output_tokens']}")
print(f"Latency: {execution['latency_seconds']} seconds")

run_id = uuid.uuid4().hex[:12]

output = {
    "experiment_id": "PILOT-004",
    "run_id": run_id,
    "timestamp": datetime.now(
        timezone.utc
    ).isoformat(),
    "task_id": task["task_id"],
    "public_task": public_task,
    "perturbation": event,
    "execution": execution,
    "metrics": metrics,
    "final_state": environment.snapshot(),
    "history": environment.get_history()
}

results_dir = ROOT / "results"
results_dir.mkdir(exist_ok=True)

path = results_dir / f"pilot_004_{run_id}.json"

with open(path, "w") as file:
    json.dump(output, file, indent=2)

print(f"\nEvidence saved: {path}")

if (
    metrics["strict_success"]
    and execution["status"] == "completed"
):
    print("Model evaluation: PASS")
else:
    print("Model evaluation: FAIL")
