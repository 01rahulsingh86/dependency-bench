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

from environments.selective_events import (
    SelectiveEventController
)

from evaluators.selective_metrics import (
    evaluate_selective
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
    "task_id": task["task_id"],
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
        "External updates may arrive during execution.",
        "After an external event, update only records "
        "whose correct values have changed.",
        "Do not rewrite records that remain valid, "
        "including same-value writes.",
        "Complete using the latest source information."
    ]
}

agent = LLMAgent(
    model=args.model,
    max_rounds=80
)

root = Path(__file__).resolve().parents[1]

run_id = uuid.uuid4().hex[:12]

directory = root / "results" / f"pilot_008_{run_id}"

directory.mkdir(parents=True)

schedule = [
    {"repeat": repeat, "condition": condition}
    for repeat in range(1, args.repeats + 1)
    for condition in ["control", "dynamic"]
]

random.Random(args.seed).shuffle(schedule)

manifest = {
    "experiment_id": "PILOT-008",
    "model": agent.model,
    "run_id": run_id,
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "schedule": schedule,
    "public_task": public_task,
    "hidden_task": task
}

(directory / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

summaries = []

print("\n=== DEPENDENCYBENCH: PILOT 008 ===")
print(f"Model: {agent.model}")
print(f"Episodes: {len(schedule)}")

for index, episode in enumerate(schedule, 1):

    condition = episode["condition"]

    env = StateEnvironment(
        task["initial_state"]
    )

    controller = SelectiveEventController(
        task, condition
    )

    execution = None
    error = None

    print(
        f"\n=== EPISODE {index}: "
        f"{condition.upper()} ==="
    )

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

    completed = (
        execution is not None
        and execution["status"] == "completed"
    )

    metrics = None

    if controller.triggered:

        metrics = evaluate_selective(
            env,
            task,
            controller.event,
            condition
        )

    strict = bool(
        completed
        and controller.triggered
        and metrics
        and metrics["strict_success"]
    )

    result = {
        **episode,
        "episode_id": index,
        "event_triggered": controller.triggered,
        "trigger_round": controller.trigger_round,
        "completed": completed,
        "strict_success": strict,
        "infrastructure_error": error,
        "event": controller.event,
        "metrics": metrics,
        "execution": execution,
        "history": env.get_history(),
        "final_state": env.snapshot()
    }

    path = directory / f"episode_{index:03d}.json"

    path.write_text(
        json.dumps(result, indent=2)
    )

    summaries.append({
        **episode,
        "episode_id": index,
        "event_triggered": controller.triggered,
        "strict_success": strict,
        "metrics": metrics,
        "infrastructure_error": error,
        "tool_calls": (
            execution["tool_calls"]
            if execution else None
        )
    })

    (directory / "summary.json").write_text(
        json.dumps(summaries, indent=2)
    )

    print("\n=== EVALUATION ===")
    print(f"Event triggered: {controller.triggered}")
    print(f"Completed: {completed}")
    print(f"Strict success: {strict}")

    if metrics:
        for key, value in metrics.items():
            print(f"{key}: {value}")

    print(f"Infrastructure error: {error}")
    print(f"Evidence saved: {path}")


print("\n=== PILOT 008 SUMMARY ===")

for item in summaries:

    print(json.dumps(item, indent=2))

print(f"\nResults directory: {directory}")
