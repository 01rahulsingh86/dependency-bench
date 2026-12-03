import argparse
import json
import random
import uuid
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from itertools import product

from environments.state import StateEnvironment
from environments.dynamic_events import DynamicEventController
from evaluators.metrics import evaluate
from agents.llm_agent import LLMAgent


ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()

parser.add_argument(
    "--repeats", type=int, default=1
)

parser.add_argument(
    "--thresholds",
    nargs="+",
    type=int,
    default=[1, 2, 3, 5]
)

parser.add_argument(
    "--seed", type=int, default=42
)

parser.add_argument(
    "--model", default=None
)

args = parser.parse_args()

task_path = ROOT / "tasks/finance_001.json"
base_task = json.loads(task_path.read_text())

affected = base_task["affected_nodes"]
protected = base_task["protected_nodes"]

assert args.repeats > 0
assert all(
    1 <= n <= len(affected)
    for n in args.thresholds
)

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

agent = LLMAgent(
    model=args.model,
    max_rounds=30
)

run_id = uuid.uuid4().hex[:12]

output_dir = (
    ROOT / "results" / f"pilot_006_{run_id}"
)

output_dir.mkdir(parents=True, exist_ok=False)

rng = random.Random(args.seed)

schedule = []

for repeat, threshold in product(
    range(1, args.repeats + 1),
    args.thresholds
):
    conditions = ["control", "dynamic"]
    rng.shuffle(conditions)

    for condition in conditions:
        schedule.append({
            "repeat": repeat,
            "threshold": threshold,
            "condition": condition
        })

manifest = {
    "experiment_id": "PILOT-006",
    "run_id": run_id,
    "timestamp": datetime.now(
        timezone.utc
    ).isoformat(),
    "model": agent.model,
    "seed": args.seed,
    "max_rounds": 30,
    "schedule": schedule,
    "public_task": public_task,
    "initial_state": initial_state,
    "dataset_sha256": hashlib.sha256(
        task_path.read_bytes()
    ).hexdigest()
}

(output_dir / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

print("\n=== DEPENDENCYBENCH: PILOT 006 ===")
print(f"Model: {agent.model}")
print(f"Planned episodes: {len(schedule)}")
print(f"Output: {output_dir}")

results = []

for index, episode in enumerate(schedule, 1):

    threshold = episode["threshold"]
    condition = episode["condition"]
    repeat = episode["repeat"]

    print(
        f"\n=== EPISODE {index}/{len(schedule)} ==="
    )
    print(
        f"Threshold={threshold}, "
        f"Condition={condition}, "
        f"Repeat={repeat}"
    )

    environment = StateEnvironment(initial_state)

    controller = DynamicEventController(
        expected_before=expected_before,
        affected_nodes=affected,
        condition=condition,
        trigger_after=threshold
    )

    execution = None
    error = None

    try:
        execution = agent.run(
            environment,
            public_task,
            event_controller=controller
        )
    except Exception as exc:
        error = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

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

    completed = (
        execution is not None
        and execution["status"] == "completed"
    )

    strict_episode_success = bool(
        exposed
        and completed
        and metrics["strict_success"]
    )

    invalidated_at_event = []
    recovered = []

    if condition == "dynamic" and exposed:

        before_event = controller.event["before"]

        invalidated_at_event = [
            key for key in affected
            if before_event[key] == expected_before[key]
            and expected_before[key] != expected[key]
        ]

        final_state = environment.snapshot()

        recovered = [
            key for key in invalidated_at_event
            if final_state[key] == expected[key]
        ]

    recovery_rate = (
        len(recovered) / len(invalidated_at_event)
        if invalidated_at_event else None
    )

    result = {
        **episode,
        "episode_id": index,
        "event_triggered": exposed,
        "trigger_round": controller.trigger_round,
        "completed": completed,
        "strict_episode_success": strict_episode_success,
        "infrastructure_error": error,
        "invalidated_at_event": invalidated_at_event,
        "recovered_records": recovered,
        "recovery_rate": recovery_rate,
        "event": controller.event,
        "execution": execution,
        "metrics": metrics,
        "final_state": environment.snapshot(),
        "history": environment.get_history()
    }

    filename = (
        f"episode_{index:03d}_"
        f"{condition}_t{threshold}_r{repeat}.json"
    )

    (output_dir / filename).write_text(
        json.dumps(result, indent=2)
    )

    results.append(result)

    print(f"Event exposed: {exposed}")
    print(f"Completed: {completed}")
    print(f"Strict episode success: {strict_episode_success}")
    print(f"Recovery rate: {recovery_rate}")
    print(f"Infrastructure error: {error}")

    if execution:
        print(f"Tool calls: {execution['tool_calls']}")

    print(f"Evidence saved: {filename}")

    # Persist progress after every episode.
    (output_dir / "progress.json").write_text(
        json.dumps({
            "planned": len(schedule),
            "recorded": len(results),
            "results": [
                {
                    "episode_id": r["episode_id"],
                    "condition": r["condition"],
                    "threshold": r["threshold"],
                    "repeat": r["repeat"],
                    "event_triggered": r["event_triggered"],
                    "completed": r["completed"],
                    "strict_success": r["strict_episode_success"],
                    "recovery_rate": r["recovery_rate"],
                    "infrastructure_error": r["infrastructure_error"]
                }
                for r in results
            ]
        }, indent=2)
    )

print("\n=== EXPERIMENT COMPLETE ===")
print(f"Recorded episodes: {len(results)}")
print(f"Evidence directory: {output_dir}")
