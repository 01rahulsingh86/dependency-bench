import argparse
import json
import time
import uuid
import hashlib

from pathlib import Path
from datetime import datetime, timezone

from benchmark.dataset import load_tasks, public_view
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.unified import evaluate_task
from agents.symbolic_adapter import SymbolicAdapter


ROOT = Path(__file__).resolve().parents[1]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--task")
    parser.add_argument("--list", action="store_true")

    parser.add_argument(
        "--agent",
        choices=["symbolic", "llm"],
        default="symbolic"
    )

    parser.add_argument("--model", default=None)

    args = parser.parse_args()

    tasks = load_tasks()

    if args.list:

        print("\n=== AVAILABLE BENCHMARK TASKS ===")

        for task_id, task in tasks.items():

            print(
                f"{task_id} | "
                f"{task['domain']} | "
                f"{task['description']}"
            )

        return

    if args.task not in tasks:

        parser.error(
            "Unknown task. Use --list to view tasks."
        )

    task = tasks[args.task]

    environment = StateEnvironment(
        task["initial_state"]
    )

    event = apply_perturbation(
        environment,
        task["perturbation"]
    )

    public_task = public_view(task)

    if args.agent == "symbolic":

        agent = SymbolicAdapter()

    else:

        from agents.general_agent import GeneralAgent

        agent = GeneralAgent(
            model=args.model,
            max_rounds=60
        )

    print("\n=== DEPENDENCYBENCH ===")
    print(f"Task: {task['task_id']}")
    print(f"Domain: {task['domain']}")
    print(f"Agent: {args.agent}")

    execution = None
    error = None

    start = time.perf_counter()

    try:

        execution = agent.run(
            environment,
            public_task
        )

    except Exception as exc:

        error = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

    latency = time.perf_counter() - start

    metrics = evaluate_task(
        environment,
        task
    )

    completed = (
        execution is not None
        and execution["status"] == "completed"
    )

    episode_success = bool(
        completed and metrics["strict_success"]
    )

    trajectory_success = bool(
        completed and metrics["trajectory_success"]
    )

    result = {
        "benchmark_version": "1.0-dev",
        "protocol": "single_pre_execution_perturbation",
        "run_id": uuid.uuid4().hex[:12],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "task_id": task["task_id"],
        "domain": task["domain"],
        "agent": args.agent,
        "requested_model": args.model,
        "task_sha256": hashlib.sha256(
            json.dumps(
                task, sort_keys=True
            ).encode()
        ).hexdigest(),

        "completed": completed,
        "strict_episode_success": episode_success,
        "trajectory_episode_success": trajectory_success,

        "latency_seconds": round(latency, 3),
        "infrastructure_error": error,

        "public_task": public_task,
        "event": event,
        "execution": execution,
        "metrics": metrics,
        "expected_state": task["expected_state"],
        "final_state": environment.snapshot(),
        "history": environment.get_history()
    }

    directory = ROOT / "results" / "v1"
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / (
        f"{task['task_id']}_"
        f"{args.agent}_"
        f"{result['run_id']}.json"
    )

    path.write_text(
        json.dumps(result, indent=2)
    )

    print("\n=== EVALUATION ===")
    print(json.dumps(metrics, indent=2))

    print("\n=== EXECUTION ===")
    print(f"Completed: {completed}")

    if execution:
        print(f"Tool calls: {execution['tool_calls']}")

    print(f"Latency: {latency:.3f}s")
    print(f"Infrastructure error: {error}")
    print(f"Strict success: {episode_success}")
    print(f"Trajectory success: {trajectory_success}")
    print(f"Evidence saved: {path}")


if __name__ == "__main__":
    main()
