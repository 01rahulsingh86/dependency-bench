import json
import statistics

from pathlib import Path
from collections import defaultdict, Counter


groups = defaultdict(list)
episodes = []
matched = {}


def mean(values):

    values = [v for v in values if v is not None]

    return statistics.mean(values) if values else None


for directory in sorted(
    Path("results").glob("density_006_*")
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
        status = execution.get("status")

        model = manifest["requested_model"]
        architecture = e["architecture"]

        if e.get("infrastructure_error"):

            outcome = "infrastructure_error"

        elif status == "parallel_tool_protocol_violation":

            outcome = "protocol_incompatibility"

        elif e["strict_success"]:

            outcome = "strict_success"

        else:

            outcome = "task_failure"

        record = {
            "model": model,
            "resolved_model": execution.get(
                "resolved_model"
            ),
            "architecture": architecture,
            "seed": e["seed"],
            "density": e["density"],
            "outcome": outcome,
            "status": status,

            "event_exposed": e["event_exposed"],
            "strict_success": e["strict_success"],
            "trajectory_success": e["trajectory_success"],
            "exact_final_state": e["exact_final_state"],
            "completed": e["completed"],

            "recovery_rate": e["recovery_rate"],
            "overreach_rate": e["overreach_rate"],

            "proposed_writes": execution.get(
                "proposed_writes"
            ),

            "rejected_writes": execution.get(
                "rejected_write_count"
            ),

            "verification_attempts": execution.get(
                "verification_attempts"
            ),

            "rejected_completions": sum(
                not v["verified"]
                for v in execution.get(
                    "verification_history", []
                )
            ),

            "false_completion": (
                e["completed"]
                and not e["exact_final_state"]
            ),

            "tool_calls": execution.get("tool_calls"),
            "input_tokens": execution.get("input_tokens"),
            "output_tokens": execution.get("output_tokens"),

            "wall_latency_seconds": execution.get(
                "latency_seconds"
            ),

            "infrastructure_error": e.get(
                "infrastructure_error"
            ),

            "evidence": str(path)
        }

        episodes.append(record)

        groups[(model, architecture)].append(record)

        key = (
            model,
            architecture,
            e["seed"],
            e["density"]
        )

        if outcome in {"strict_success", "task_failure"}:

            if key in matched:
                raise ValueError(
                    f"Duplicate evaluable episode: {key}"
                )

            matched[key] = record


reports = []

for (model, architecture), rows in sorted(groups.items()):

    valid = [
        r for r in rows
        if r["outcome"] in {
            "strict_success",
            "task_failure"
        }
    ]

    exposed = [
        r for r in valid if r["event_exposed"]
    ]

    report = {
        "model": model,
        "architecture": architecture,

        "attempts": len(rows),
        "evaluable_episodes": len(valid),

        "outcomes": dict(Counter(
            r["outcome"] for r in rows
        )),

        "strict_success_rate": mean([
            r["strict_success"] for r in valid
        ]),

        "strict_success_per_attempt": mean([
            r["outcome"] == "strict_success"
            for r in rows
        ]),

        "trajectory_success_rate": mean([
            r["trajectory_success"] for r in valid
        ]),

        "event_exposure_rate": mean([
            r["event_exposed"] for r in valid
        ]),

        "exact_final_state_rate": mean([
            r["exact_final_state"] for r in valid
        ]),

        "recovery_recall": mean([
            r["recovery_rate"] for r in exposed
        ]),

        "overreach_rate": mean([
            r["overreach_rate"] for r in exposed
        ]),

        "false_completions": sum(
            r["false_completion"] for r in valid
        ),

        "rejected_writes": sum(
            r["rejected_writes"] or 0
            for r in valid
        ),

        "rejected_completions": sum(
            r["rejected_completions"] for r in valid
        ),

        "mean_tool_calls": mean([
            r["tool_calls"] for r in valid
        ]),

        "mean_input_tokens": mean([
            r["input_tokens"] for r in valid
        ]),

        "mean_output_tokens": mean([
            r["output_tokens"] for r in valid
        ]),

        "mean_wall_latency_seconds": mean([
            r["wall_latency_seconds"] for r in valid
        ])
    }

    reports.append(report)

    print("\n" + "=" * 60)
    print(json.dumps(report, indent=2))


print("\n=== INDIVIDUAL EPISODE RESULTS ===")

for row in sorted(
    episodes,
    key=lambda r: (
        r["model"],
        r["architecture"],
        r["density"]
    )
):

    print(
        row["model"],
        "|", row["architecture"],
        "|", row["density"],
        "|", row["outcome"],
        "| recovery:", row["recovery_rate"]
    )

output = Path(
    "results/cross_provider_analysis.json"
)

output.write_text(json.dumps({
    "experiment": "DENSITY-006",
    "total_attempts": len(episodes),
    "outcomes": dict(Counter(
        r["outcome"] for r in episodes
    )),
    "reports": reports,
    "episodes": episodes
}, indent=2))

print("\n=== CAMPAIGN OUTCOMES ===")

print(json.dumps(
    dict(Counter(
        r["outcome"] for r in episodes
    )),
    indent=2
))

print("Evidence saved:", output)
print("=== CROSS-PROVIDER ANALYSIS COMPLETE ===")
