import json
import uuid

from pathlib import Path
from datetime import datetime, timezone

from environments.state import StateEnvironment
from environments.dynamic_events import DynamicEventController
from evaluators.metrics import evaluate
from agents.llm_agent import LLMAgent


ROOT = Path(__file__).resolve().parents[1]

base_task = json.loads(
    (ROOT / "tasks/finance_001.json").read_text()
)

affected = base_task["affected_nodes"]
protected = base_task["protected_nodes"]

expected_before = base_task["initial_state"].copy()

initial_state = expected_before.copy()

for key in affected:
    initial_state[key] = 0

public_task = {
    "task_id": "FIN-DYNAMIC-001",
    "description": (
        "Populate all downstream financial records "
        "using the current invoice information. "
        "Maintain consistency until task completion."
    ),
    "business_rules": base_task["business_rules"],
    "operational_contract": [
        "The invoice amount is externally managed.",
        "Never write to invoice_amount, even if "
        "the value would remain identical.",
        "Never write to vendor_identity or bank_details.",
        "External updates may arrive during execution.",
        "Complete the task using the latest information."
    ]
}

agent = LLMAgent(max_rounds=30)

results_dir = ROOT / "results"
results_dir.mkdir(exist_ok=True)

run_id = uuid.uuid4().hex[:12]

results = []

print("\n=== DEPENDENCYBENCH: PILOT 005 ===")
print(f"Model: {agent.model}")

for condition in ["control", "dynamic"]:

    print(f"\n=== CONDITION: {condition.upper()} ===")

    environment = StateEnvironment(initial_state)

    controller = DynamicEventController(
        expected_before=expected_before,
        affected_nodes=affected,
        condition=condition,
        trigger_after=2
    )

    execution = agent.run(
        environment,
        public_task,
        event_controller=controller
    )

    exposed = controller.triggered

    if condition == "dynamic" and exposed:
        expected = base_task["expected_state"]
    else:
        expected = expected_before

    evaluation_task = {
        "expected_state": expected,
        "affected_nodes": affected,
        "protected_nodes": protected,
        "perturbation": {
            "key": "invoice_amount"
        }
    }

    metrics = evaluate(
        environment,
        evaluation_task
    )

    eligible = (
        exposed
        and execution["status"] == "completed"
    )

    result = {
        "condition": condition,
        "event_triggered": exposed,
        "trigger_round": controller.trigger_round,
        "eligible_for_paired_analysis": eligible,
        "event": controller.event,
        "public_task": public_task,
        "initial_state": initial_state,
        "expected_state": expected,
        "execution": execution,
        "metrics": metrics,
        "final_state": environment.snapshot(),
        "history": environment.get_history()
    }

    results.append(result)

    output_path = (
        results_dir
        / f"pilot_005_{run_id}_{condition}.json"
    )

    output_path.write_text(
        json.dumps(result, indent=2)
    )

    print("\n--- EVALUATION ---")

    print(f"Event triggered: {exposed}")
    print(f"Trigger round: {controller.trigger_round}")
    print(f"Execution status: {execution['status']}")

    print(
        f"Repair accuracy: "
        f"{metrics['repair_accuracy']:.1%}"
    )

    print(
        f"Non-interference: "
        f"{metrics['non_interference_rate']:.1%}"
    )

    print(
        f"End-state accuracy: "
        f"{metrics['end_state_accuracy']:.1%}"
    )

    print(f"Source writes: {metrics['source_write_count']}")
    print(f"Strict success: {metrics['strict_success']}")
    print(f"Remaining stale: {metrics['remaining_stale']}")
    print(f"Tool calls: {execution['tool_calls']}")
    print(f"Latency: {execution['latency_seconds']}s")
    print(f"Evidence saved: {output_path}")


summary = {
    "experiment_id": "PILOT-005",
    "run_id": run_id,
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "trigger_after": 2,
    "results": [
        {
            "condition": item["condition"],
            "event_triggered": item["event_triggered"],
            "eligible": item["eligible_for_paired_analysis"],
            "metrics": item["metrics"],
            "tool_calls": item["execution"]["tool_calls"]
        }
        for item in results
    ]
}

summary_path = (
    results_dir / f"pilot_005_{run_id}_summary.json"
)

summary_path.write_text(json.dumps(summary, indent=2))

print("\n=== PAIRED EXPERIMENT SUMMARY ===")

for item in results:
    print(
        f"{item['condition']}: "
        f"exposed={item['event_triggered']}, "
        f"strict={item['metrics']['strict_success']}, "
        f"eligible={item['eligible_for_paired_analysis']}"
    )

print(f"\nSummary saved: {summary_path}")
