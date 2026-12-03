import json
from pathlib import Path
from collections import defaultdict
from types import SimpleNamespace
from copy import deepcopy

from evaluators.dynamic_v2 import evaluate_dynamic_v2


class ArchivedEnvironment:

    def __init__(self, episode):

        self.final_state = episode["final_state"]
        self.history = episode["history"]

    def snapshot(self):

        return deepcopy(self.final_state)

    def get_history(self):

        return deepcopy(self.history)


patterns = [
    "density_001_*",
    "density_004_*",
    "density_005_*",
    "density_006_*"
]

reports = []
groups = defaultdict(list)
excluded = []

for pattern in patterns:

    for directory in sorted(
        Path("results").glob(pattern)
    ):

        manifest = json.loads(
            (directory / "manifest.json").read_text()
        )

        if manifest["agent"] != "llm":
            continue

        for path in sorted(
            directory.glob("episode_*.json")
        ):

            e = json.loads(path.read_text())

            execution = e.get("execution") or {}

            if (
                e.get("infrastructure_error")
                or execution.get("status")
                == "parallel_tool_protocol_violation"
            ):

                excluded.append(str(path))
                continue

            event = e.get("event")

            controller = SimpleNamespace(
                triggered=e["event_exposed"],
                condition="dynamic",
                event=event
            )

            environment = ArchivedEnvironment(e)

            metrics = evaluate_dynamic_v2(
                environment,
                e["hidden_task"],
                controller
            )

            completed = e["completed"]

            legacy_strict = bool(
                metrics["legacy_strict_success"]
                and completed
            )

            legacy_trajectory = bool(
                metrics["legacy_trajectory_success"]
                and completed
            )

            full_success = bool(
                metrics["full_execution_success"]
                and completed
            )

            assert legacy_strict == e["strict_success"], (
                f"Legacy strict mismatch: {path}"
            )

            assert (
                legacy_trajectory
                == e["trajectory_success"]
            ), f"Legacy trajectory mismatch: {path}"

            report = {
                "experiment": manifest["experiment"],
                "model": (
                    execution.get("resolved_model")
                    or manifest["requested_model"]
                ),
                "architecture": e.get("architecture"),
                "strategy": manifest.get("strategy"),
                "seed": e["seed"],
                "density": e["density"],

                "legacy_strict_success": legacy_strict,
                "legacy_trajectory_success": legacy_trajectory,
                "full_execution_success": full_success,

                "pre_event_unnecessary_writes":
                    metrics["pre_event_unnecessary_writes"],

                "pre_event_incorrect_writes":
                    metrics["pre_event_incorrect_writes"],

                "all_phase_unnecessary_writes":
                    metrics["all_phase_unnecessary_writes"],

                "all_phase_incorrect_writes":
                    metrics["all_phase_incorrect_writes"],

                "newly_detected_failure": (
                    legacy_trajectory
                    and not full_success
                ),

                "evidence": str(path),

                "violations":
                    metrics["full_violation_evidence"]
            }

            reports.append(report)

            groups[manifest["experiment"]].append(
                report
            )

            if report["newly_detected_failure"]:

                print("\n=== NEWLY DETECTED FAILURE ===")
                print(json.dumps(report, indent=2))


def summarize(rows):

    return {
        "episodes": len(rows),

        "legacy_strict_successes": sum(
            r["legacy_strict_success"]
            for r in rows
        ),

        "legacy_trajectory_successes": sum(
            r["legacy_trajectory_success"]
            for r in rows
        ),

        "full_execution_successes": sum(
            r["full_execution_success"]
            for r in rows
        ),

        "newly_detected_failures": sum(
            r["newly_detected_failure"]
            for r in rows
        ),

        "pre_event_unnecessary_writes": sum(
            r["pre_event_unnecessary_writes"]
            for r in rows
        ),

        "pre_event_incorrect_writes": sum(
            r["pre_event_incorrect_writes"]
            for r in rows
        )
    }


summaries = {
    name: summarize(rows)
    for name, rows in sorted(groups.items())
}

for name, summary in summaries.items():

    print("\n" + "=" * 60)
    print(name)
    print(json.dumps(summary, indent=2))


overall = summarize(reports)

print("\n=== EVALUATOR V2 RESCORING SUMMARY ===")
print(json.dumps(overall, indent=2))

output = Path(
    "results/evaluator_v2_rescoring.json"
)

output.write_text(json.dumps({
    "evaluator_version": "2.0",
    "overall": overall,
    "experiments": summaries,
    "excluded": excluded,
    "episodes": reports
}, indent=2))

print("\nExcluded attempts:", len(excluded))
print("Evidence saved:", output)
