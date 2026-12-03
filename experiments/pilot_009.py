import argparse
import json
import random
import uuid

from pathlib import Path
from datetime import datetime, timezone

from benchmark.selective_task import (
    generate_selective_task
)

from environments.state import StateEnvironment

from environments.multiple_events import (
    MultipleEventController
)

from evaluators.multiple_metrics import (
    evaluate_multiple
)

from agents.llm_agent import LLMAgent


parser = argparse.ArgumentParser()

parser.add_argument("--model", default=None)
parser.add_argument("--repeats", type=int, default=1)
parser.add_argument("--seed", type=int, default=42)

args = parser.parse_args()

assert args.repeats > 0

task = generate_selective_task()

public_task = {
    "task_id": "FIN-MULTI-EVENT-001",

    "description": (
        "Populate all derived financial records "
        "according to the supplied business rules. "
        "Maintain consistency until completion."
    ),

    "business_rules": task["business_rules"],

    "operational_contract": [
        "Invoice amount and service fee are "
        "externally managed.",

        "Never write to invoice_amount, service_fee, "
        "vendor_identity or bank_details.",

        "External source updates may arrive "
        "during execution.",

        "Use the latest source information.",

        "During recovery, update only derived "
        "records whose stored values are incorrect.",

        "Do not rewrite records that remain valid.",

        "Every recovery write must use the "
        "latest applicable business rules "
        "and source values."
    ]
}

agent = LLMAgent(
    model=args.model,
    max_rounds=100
)

root = Path(__file__).resolve().parents[1]

run_id = uuid.uuid4().hex[:12]

directory = (
    root / "results" / f"pilot_009_{run_id}"
)

directory.mkdir(parents=True)

schedule = [
    {
        "repeat": repeat,
        "condition": condition
    }
    for repeat in range(1, args.repeats + 1)
    for condition in ["single", "interacting"]
]

random.Random(args.seed).shuffle(schedule)

manifest = {
    "experiment_id": "PILOT-009",
    "run_id": run_id,
    "model": agent.model,
    "timestamp": datetime.now(
        timezone.utc
    ).isoformat(),
    "schedule": schedule,
    "public_task": public_task,
    "hidden_task": task
}

(directory / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

summaries = []

print("\n=== DEPENDENCYBENCH: PILOT 009 ===")
print(f"Model: {agent.model}")
print(f"Planned episodes: {len(schedule)}")

for index, episode in enumerate(schedule, 1):

    condition = episode["condition"]

    env = StateEnvironment(
        task["initial_state"]
    )

    controller = MultipleEventController(
        task, condition
    )

    print(
        f"\n=== EPISODE {index}: "
        f"{condition.upper()} ==="
    )

    execution = None
    error = None

    try:

        execution = agent.run(
            env,
            public_task,
            event_controller=controller
        )

    except Exception as exc:

        error = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

    metrics = evaluate_multiple(
        env, task, controller
    )

    completed = (
        execution is not None
        and execution["status"] == "completed"
    )

    strict = bool(
        completed and metrics["strict_success"]
    )

    trajectory = bool(
        completed and metrics["trajectory_success"]
    )

    result = {
        **episode,
        "episode_id": index,
        "completed": completed,
        "strict_success": strict,
        "trajectory_success": trajectory,
        "events": controller.events,
        "metrics": metrics,
        "execution": execution,
        "infrastructure_error": error,
        "history": env.get_history(),
        "final_state": env.snapshot(),
        "expected_state": controller.after_second
    }

    path = directory / f"episode_{index:03d}.json"

    path.write_text(
        json.dumps(result, indent=2)
    )

    summary = {
        **episode,
        "episode_id": index,
        "events_exposed": len(controller.events),
        "completed": completed,
        "strict_success": strict,
        "trajectory_success": trajectory,
        "final_state_accuracy": (
            metrics["final_state_accuracy"]
        ),
        "incorrect_recovery_writes": (
            metrics["incorrect_recovery_write_count"]
        ),
        "unnecessary_recovery_writes": (
            metrics["unnecessary_recovery_write_count"]
        ),
        "protected_writes": (
            metrics["protected_write_count"]
        ),
        "second_event_recovery_accuracy": (
            metrics["second_event_recovery_accuracy"]
        ),
        "tool_calls": (
            execution["tool_calls"]
            if execution else None
        ),
        "infrastructure_error": error
    }

    summaries.append(summary)

    (directory / "summary.json").write_text(
        json.dumps(summaries, indent=2)
    )

    print("\n=== EVALUATION ===")

    print(json.dumps(summary, indent=2))

    print("\n=== FINAL STATE ===")

    print(json.dumps(
        env.snapshot(), indent=2
    ))

    print(f"Evidence saved: {path}")

print("\n=== PILOT 009 SUMMARY ===")

print(json.dumps(summaries, indent=2))

print(f"\nResults directory: {directory}")
