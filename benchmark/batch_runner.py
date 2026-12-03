import argparse
import subprocess
import sys

from benchmark.dataset import load_tasks


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--agent",
        choices=["symbolic", "llm"],
        default="symbolic"
    )

    parser.add_argument("--model")
    parser.add_argument("--domain")
    parser.add_argument("--repeats", type=int, default=1)

    args = parser.parse_args()

    if args.repeats < 1:
        parser.error("Repeats must be positive")

    tasks = load_tasks()

    selected = [
        task_id
        for task_id, task in tasks.items()
        if not args.domain
        or task["domain"] == args.domain
    ]

    if not selected:
        parser.error("No matching tasks")

    print("\n=== DEPENDENCYBENCH BATCH ===", flush=True)

    print(f"Agent: {args.agent}", flush=True)
    print(f"Tasks: {len(selected)}", flush=True)

    total = len(selected) * args.repeats
    print(f"Episodes: {total}", flush=True)

    index = 0
    failures = []

    for repeat in range(args.repeats):

        for task_id in selected:

            index += 1

            print(
                f"\n=== EPISODE {index}/{total}: "
                f"{task_id} ===",
                flush=True
            )

            command = [
                sys.executable,
                "-m",
                "benchmark.runner",
                "--task",
                task_id,
                "--agent",
                args.agent
            ]

            if args.model:
                command.extend([
                    "--model", args.model
                ])

            result = subprocess.run(command)

            if result.returncode != 0:

                failures.append({
                    "task_id": task_id,
                    "repeat": repeat + 1,
                    "returncode": result.returncode
                })

    print("\n=== BATCH EXECUTION COMPLETE ===")

    print(f"Episodes attempted: {index}")
    print(f"Process failures: {len(failures)}")

    for failure in failures:
        print(failure)

    print("Evidence directory: results/v1")


if __name__ == "__main__":
    main()
