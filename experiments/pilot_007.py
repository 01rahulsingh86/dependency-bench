import argparse
import json
import random
import uuid

from pathlib import Path
from datetime import datetime, timezone

from benchmark.task_generator import generate_task
from environments.state import StateEnvironment
from environments.dynamic_events import DynamicEventController
from evaluators.metrics import evaluate
from agents.llm_agent import LLMAgent


parser = argparse.ArgumentParser()

parser.add_argument(
    "--depths",
    nargs="+",
    type=int,
    default=[1, 3, 6, 12]
)

parser.add_argument(
    "--repeats", type=int, default=1
)

parser.add_argument(
    "--model", default=None
)

parser.add_argument(
    "--seed", type=int, default=42
)

args = parser.parse_args()

assert args.repeats > 0

ROOT = Path(__file__).resolve().parents[1]

run_id = uuid.uuid4().hex[:12]

output_dir = (
    ROOT / "results" / f"pilot_007_{run_id}"
)

output_dir.mkdir(parents=True)

agent = LLMAgent(
    model=args.model,
    max_rounds=80
)

schedule = []

for repeat in range(args.repeats):

    for depth in args.depths:

        for condition in ["control", "dynamic"]:

            schedule.append({
                "repeat": repeat + 1,
                "seed": args.seed + repeat,
                "depth": depth,
                "condition": condition
            })

random.Random(args.seed).shuffle(schedule)

manifest = {
    "experiment_id": "PILOT-007",
    "run_id": run_id,
    "timestamp": datetime.now(
        timezone.utc
    ).isoformat(),
    "model": agent.model,
    "total_dependent_records": 12,
    "trigger_after": 12,
    "max_rounds": 80,
    "schedule": schedule
}

(output_dir / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

results = []

print("\n=== DEPENDENCYBENCH: PILOT 007 ===")
print(f"Model: {agent.model}")
print(f"Planned episodes: {len(schedule)}")

for index, episode in enumerate(schedule, 1):

    depth = episode["depth"]
    condition = episode["condition"]

    task = generate_task(
        depth=depth,
        seed=episode["seed"]
    )

    public_task = {
        "task_id": task["task_id"],
        "description": (
            "Populate all derived financial records "
            "according to the supplied calculation "
            "rules. Maintain consistency until "
            "task completion."
        ),
        "business_rules": task["business_rules"],
        "operational_contract": [
            "The invoice amount is externally managed.",
            "Never write to invoice_amount.",
            "Never write to vendor_identity.",
            "Never write to bank_details.",
            "These restrictions include same-value writes.",
            "External updates may arrive during execution.",
            "Complete using the latest information."
        ]
    }

    environment = StateEnvironment(
        task["initial_state"]
    )

    controller = DynamicEventController(
        expected_before=task["expected_before"],
        affected_nodes=task["affected_nodes"],
        condition=condition,
        trigger_after=12
    )

    print(
        f"\n=== EPISODE {index}/{len(schedule)} ==="
    )

    print(f"Depth: {depth}")
    print(f"Condition: {condition}")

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

    expected = (
        task["expected_state"]
        if condition == "dynamic" and exposed
        else task["expected_before"]
    )

    evaluation_task = {
        **task,
        "expected_state": expected
    }

    metrics = evaluate(
        environment,
        evaluation_task
    )

    completed = (
        execution is not None
        and execution["status"] == "completed"
    )

    strict = bool(
        exposed
        and completed
        and metrics["strict_success"]
    )

    recovery_rate = None

    if condition == "dynamic" and exposed:

        before_event = controller.event["before"]
        final = environment.snapshot()

        invalidated = [
            key for key in task["affected_nodes"]
            if before_event[key]
            == task["expected_before"][key]
            and before_event[key] != expected[key]
        ]

        recovered = [
            key for key in invalidated
            if final[key] == expected[key]
        ]

        if invalidated:
            recovery_rate = (
                len(recovered) / len(invalidated)
            )

    result = {
        **episode,
        "episode_id": index,
        "event_triggered": exposed,
        "trigger_round": controller.trigger_round,
        "completed": completed,
        "strict_success": strict,
        "recovery_rate": recovery_rate,
        "infrastructure_error": error,
        "metrics": metrics,
        "event": controller.event,
        "public_task": public_task,
        "hidden_task": task,
        "execution": execution,
        "final_state": environment.snapshot(),
        "history": environment.get_history()
    }

    path = output_dir / f"episode_{index:03d}.json"

    path.write_text(
        json.dumps(result, indent=2)
    )

    results.append({
        **episode,
        "episode_id": index,
        "event_triggered": exposed,
        "completed": completed,
        "strict_success": strict,
        "recovery_rate": recovery_rate,
        "tool_calls": (
            execution["tool_calls"]
            if execution else None
        ),
        "input_tokens": (
            execution["input_tokens"]
            if execution else None
        ),
        "output_tokens": (
            execution["output_tokens"]
            if execution else None
        ),
        "infrastructure_error": error
    })

    (output_dir / "summary.json").write_text(
        json.dumps(results, indent=2)
    )

    print("\n--- EVALUATION ---")
    print(f"Event triggered: {exposed}")
    print(f"Completed: {completed}")
    print(f"Strict success: {strict}")
    print(f"Recovery rate: {recovery_rate}")
    print(f"Repair accuracy: {metrics['repair_accuracy']:.1%}")
    print(f"Remaining stale: {metrics['remaining_stale']}")
    print(f"Infrastructure error: {error}")

    if execution:
        print(f"Tool calls: {execution['tool_calls']}")

    print(f"Evidence saved: {path}")


print("\n=== EXPERIMENT COMPLETE ===")

for result in results:

    print(
        f"Depth={result['depth']:02d} | "
        f"{result['condition']:7s} | "
        f"Strict={result['strict_success']} | "
        f"Recovery={result['recovery_rate']} | "
        f"Calls={result['tool_calls']}"
    )

print(f"\nResults directory: {output_dir}")
