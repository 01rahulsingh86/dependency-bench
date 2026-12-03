import json
import statistics

from pathlib import Path
from collections import defaultdict


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "v1"


def main():

    groups = defaultdict(list)

    for path in sorted(RESULTS.glob("*.json")):

        result = json.loads(path.read_text())

        if "metrics" not in result:
            continue

        execution = result.get("execution") or {}

        model = (
            execution.get("resolved_model")
            or result.get("requested_model")
            or result["agent"]
        )

        key = (
            model,
            result.get("protocol", "unknown"),
            result.get("benchmark_version", "unknown")
        )

        groups[key].append(result)

    leaderboard = []

    print("\n=== DEPENDENCYBENCH LEADERBOARD ===")

    for key, episodes in groups.items():

        model, protocol, version = key

        valid = [
            e for e in episodes
            if e.get("infrastructure_error") is None
        ]

        if not valid:
            continue

        n = len(valid)

        final = sum(
            e["metrics"]["exact_final_state"]
            for e in valid
        ) / n

        strict = sum(
            e["strict_episode_success"]
            for e in valid
        ) / n

        trajectory = sum(
            e["trajectory_episode_success"]
            for e in valid
        ) / n

        tool_calls = [
            e["execution"]["tool_calls"]
            for e in valid
            if e.get("execution")
        ]

        report = {
            "model": model,
            "protocol": protocol,
            "version": version,
            "episodes": n,
            "unique_tasks": len({
                e["task_id"] for e in valid
            }),
            "evaluated_tasks": sorted({
                e["task_id"] for e in valid
            }),
            "infrastructure_errors":
                len(episodes) - n,
            "final_state_success": final,
            "strict_success": strict,
            "trajectory_success": trajectory,
            "operational_reliability_gap":
                final - strict,
            "trajectory_reliability_gap":
                final - trajectory,
            "mean_tool_calls": (
                statistics.mean(tool_calls)
                if tool_calls else None
            )
        }

        leaderboard.append(report)

        print(f"\nAgent: {model}")
        print(f"Episodes: {n}")
        print(
            f"Unique tasks: "
            f"{report['unique_tasks']}"
        )
        print(f"Final state: {final:.1%}")
        print(f"Strict success: {strict:.1%}")
        print(f"Trajectory: {trajectory:.1%}")
        print(
            f"ORG: {(final-strict)*100:.1f} pp"
        )
        print(
            f"TRG: {(final-trajectory)*100:.1f} pp"
        )
        print(
            f"Mean tool calls: "
            f"{report['mean_tool_calls']}"
        )

    path = ROOT / "results" / "leaderboard.json"

    path.write_text(
        json.dumps(leaderboard, indent=2)
    )

    print(f"\nLeaderboard saved: {path}")


if __name__ == "__main__":
    main()
