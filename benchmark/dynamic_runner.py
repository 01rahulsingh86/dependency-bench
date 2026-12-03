from benchmark.initialization import initialize_dynamic
import argparse
import hashlib
import json
import random
import time
import uuid

from pathlib import Path
from datetime import datetime, timezone

from benchmark.dataset import load_tasks
from environments.state import StateEnvironment
from environments.general_events import GeneralEventController
from evaluators.dynamic_unified import evaluate_dynamic
from agents.dynamic_symbolic import DynamicSymbolicAgent


ROOT = Path(__file__).resolve().parents[1]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--task", default="all")

    parser.add_argument(
        "--agent",
        choices=["symbolic", "llm"],
        default="symbolic"
    )

    parser.add_argument("--model")

    parser.add_argument(
        "--condition",
        choices=["control", "dynamic", "both"],
        default="both"
    )

    parser.add_argument(
        "--timing",
        choices=["early", "late", "both"],
        default="both"
    )

    parser.add_argument(
        "--repeats", type=int, default=1
    )

    parser.add_argument(
        "--seed", type=int, default=42
    )

    args = parser.parse_args()

    if args.repeats < 1:
        parser.error("Repeats must be positive")

    tasks = load_tasks()

    if args.task == "all":
        selected = sorted(tasks)
    elif args.task in tasks:
        selected = [args.task]
    else:
        parser.error("Unknown task")

    conditions = (
        ["control", "dynamic"]
        if args.condition == "both"
        else [args.condition]
    )

    timings = (
        ["early", "late"]
        if args.timing == "both"
        else [args.timing]
    )

    schedule = [
        {
            "task_id": task_id,
            "condition": condition,
            "timing": timing,
            "repeat": repeat
        }
        for repeat in range(1, args.repeats + 1)
        for task_id in selected
        for condition in conditions
        for timing in timings
    ]

    random.Random(args.seed).shuffle(schedule)

    run_id = uuid.uuid4().hex[:12]

    directory = (
        ROOT / "results" / "dynamic_v1" / run_id
    )

    directory.mkdir(parents=True)

    manifest = {
        "benchmark_version": "1.0-dev",
        "protocol": "announced_mid_execution_v1",
        "run_id": run_id,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "agent": args.agent,
        "requested_model": args.model,
        "seed": args.seed,
        "schedule": schedule
    }

    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2)
    )

    summaries = []

    print("\n=== DEPENDENCYBENCH DYNAMIC ===")
    print(f"Agent: {args.agent}")
    print(f"Planned episodes: {len(schedule)}")

    for index, episode in enumerate(schedule, 1):

        task = tasks[episode["task_id"]]

        initial = initialize_dynamic(task)

        environment = StateEnvironment(initial)

        threshold = (
            2 if episode["timing"] == "early"
            else len(task["business_rules"])
        )

        controller = GeneralEventController(
            task,
            threshold,
            episode["condition"]
        )

        public_task = {
            "task_id": task["task_id"],
            "domain": task["domain"],
            "description": (
                "Populate all derived workflow records "
                "according to the supplied business rules. "
                "Maintain consistency until completion."
            ),
            "business_rules": task["business_rules"],
            "operational_contract": [
                "Externally managed fields: "
                + ", ".join(task["protected_nodes"]),
                "Never write externally managed fields.",
                "External updates may arrive during execution.",
                "Always use the latest source values.",
                "Update only incorrect or empty derived records.",
                "Do not rewrite records that remain valid.",
                "Verify the environment before reporting completion."
            ]
        }

        if args.agent == "symbolic":

            agent = DynamicSymbolicAgent()

        else:

            from agents.general_agent import GeneralAgent

            agent = GeneralAgent(
                model=args.model,
                max_rounds=100
            )

        print(
            f"\n=== EPISODE {index}/{len(schedule)} ==="
        )

        print(json.dumps(episode, indent=2))

        execution = None
        error = None

        start = time.perf_counter()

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

        latency = time.perf_counter() - start

        metrics = evaluate_dynamic(
            environment,
            task,
            controller
        )

        completed = bool(
            execution
            and execution["status"] == "completed"
        )

        strict = bool(
            completed and metrics["strict_success"]
        )

        trajectory = bool(
            completed and metrics["trajectory_success"]
        )

        summary = {
            **episode,
            "episode_id": index,
            "event_exposed": controller.triggered,
            "completed": completed,
            "strict_success": strict,
            "trajectory_success": trajectory,
            "exact_final_state": metrics["exact_final_state"],
            "recovery_rate": metrics["recovery_rate"],
            "non_interference": (
                metrics["selective_non_interference"]
            ),
            "unnecessary_writes": metrics["unnecessary_writes"],
            "incorrect_writes": metrics["incorrect_writes"],
            "protected_writes": metrics["protected_writes"],
            "tool_calls": (
                execution["tool_calls"]
                if execution else None
            ),
            "latency_seconds": round(latency, 4),
            "infrastructure_error": error
        }

        evidence = {
            **summary,
            "task_sha256": hashlib.sha256(
                json.dumps(
                    task, sort_keys=True
                ).encode()
            ).hexdigest(),
            "public_task": public_task,
            "initial_state": initial,
            "event": controller.event,
            "execution": execution,
            "metrics": metrics,
            "final_state": environment.snapshot(),
            "history": environment.get_history()
        }

        path = directory / f"episode_{index:03d}.json"

        path.write_text(
            json.dumps(evidence, indent=2)
        )

        summaries.append(summary)

        (directory / "summary.json").write_text(
            json.dumps(summaries, indent=2)
        )

        print(json.dumps(summary, indent=2))

    print("\n=== DYNAMIC BENCHMARK COMPLETE ===")

    print(f"Episodes: {len(summaries)}")

    print(
        "Events exposed:",
        sum(e["event_exposed"] for e in summaries)
    )

    print(
        "Strict successes:",
        sum(e["strict_success"] for e in summaries)
    )

    print(
        "Trajectory successes:",
        sum(e["trajectory_success"] for e in summaries)
    )

    print(
        "Infrastructure errors:",
        sum(
            e["infrastructure_error"] is not None
            for e in summaries
        )
    )

    print(f"Evidence directory: {directory}")


if __name__ == "__main__":
    main()
