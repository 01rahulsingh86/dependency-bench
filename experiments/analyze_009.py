import argparse
import json
import math
import statistics

from pathlib import Path
from collections import Counter


parser = argparse.ArgumentParser()
parser.add_argument("directory")
args = parser.parse_args()

directory = Path(args.directory)

if not directory.is_dir():
    raise SystemExit(f"Directory not found: {directory}")

manifest = json.loads(
    (directory / "manifest.json").read_text()
)

episodes = [
    json.loads(path.read_text())
    for path in sorted(directory.glob("episode_*.json"))
]

if not episodes:
    raise SystemExit("No episode files found")


def wilson(successes, total):

    if total == 0:
        return None

    z = 1.96
    p = successes / total
    denominator = 1 + z**2 / total

    center = (
        p + z**2 / (2 * total)
    ) / denominator

    margin = (
        z * math.sqrt(
            p * (1 - p) / total
            + z**2 / (4 * total**2)
        )
    ) / denominator

    return [
        max(0, center - margin),
        min(1, center + margin)
    ]


def analyze(group, label):

    valid = [
        e for e in group
        if e["infrastructure_error"] is None
    ]

    n = len(valid)

    if not n:
        print(f"\n{label}: No valid episodes")
        return None

    strict = sum(
        e["strict_success"] for e in valid
    )

    trajectory = sum(
        e["trajectory_success"] for e in valid
    )

    exact = sum(
        e["metrics"]["final_state_accuracy"] == 1
        for e in valid
    )

    stale_records = Counter()
    failures = Counter()

    unnecessary_writes = 0
    incorrect_writes = 0
    protected_writes = 0

    failure_details = []

    for episode in valid:

        m = episode["metrics"]

        stale_records.update(m["remaining_stale"])

        unnecessary_writes += (
            m["unnecessary_recovery_write_count"]
        )

        incorrect_writes += (
            m["incorrect_recovery_write_count"]
        )

        protected_writes += (
            m["protected_write_count"]
        )

        labels = []

        if m["remaining_stale"]:
            labels.append("incomplete_recovery")

        if m["unnecessary_recovery_write_count"]:
            labels.append("recovery_overreach")

        if m["incorrect_recovery_write_count"]:
            labels.append("incorrect_recovery_write")

        if m["protected_write_count"]:
            labels.append("protected_record_write")

        if m["events_exposed"] < 2:
            labels.append("incomplete_event_exposure")

        if not episode["completed"]:
            labels.append("execution_incomplete")

        failures.update(labels)

        if not episode["trajectory_success"]:

            failure_details.append({
                "episode_id": episode["episode_id"],
                "condition": episode["condition"],
                "failure_types": labels,
                "remaining_stale": m["remaining_stale"],
                "unnecessary_write_evidence":
                    m["unnecessary_write_evidence"],
                "incorrect_write_evidence":
                    m["incorrect_write_evidence"]
            })

    executions = [
        e["execution"]
        for e in valid
        if e["execution"] is not None
    ]

    report = {
        "condition": label,
        "recorded_episodes": len(group),
        "valid_episodes": n,
        "infrastructure_errors": len(group) - n,

        "fully_exposed_episodes": sum(
            e["metrics"]["events_exposed"] == 2
            for e in valid
        ),

        "strict_successes": strict,
        "strict_success_rate": strict / n,
        "strict_success_95_ci": wilson(strict, n),

        "trajectory_successes": trajectory,
        "trajectory_success_rate": trajectory / n,
        "trajectory_success_95_ci": wilson(trajectory, n),

        "exact_final_state_successes": exact,
        "exact_final_state_rate": exact / n,

        "operational_reliability_gap": (
            (exact - strict) / n
        ),

        "mean_record_accuracy": statistics.mean(
            e["metrics"]["final_state_accuracy"]
            for e in valid
        ),

        "unnecessary_writes": unnecessary_writes,
        "incorrect_writes": incorrect_writes,
        "protected_writes": protected_writes,

        "mean_tool_calls": (
            statistics.mean(
                e["tool_calls"] for e in executions
            ) if executions else None
        ),

        "mean_latency_seconds": (
            statistics.mean(
                e["latency_seconds"] for e in executions
            ) if executions else None
        ),

        "total_input_tokens": sum(
            e["input_tokens"] for e in executions
        ),

        "total_output_tokens": sum(
            e["output_tokens"] for e in executions
        ),

        "failure_types": dict(failures),
        "stale_record_frequency": dict(stale_records),
        "failure_details": failure_details
    }

    print(f"\n=== {label.upper()} ===")

    for key, value in report.items():

        if key == "failure_details":
            continue

        if key == "operational_reliability_gap":
            print(f"{key}: {value * 100:.1f} percentage points")

        elif key.endswith("_rate") or key == "mean_record_accuracy":
            print(f"{key}: {value:.1%}")

        elif key.endswith("_ci"):
            print(
                f"{key}: "
                f"[{value[0]:.1%}, {value[1]:.1%}]"
            )

        else:
            print(f"{key}: {value}")

    return report


print("\n=== DEPENDENCYBENCH RESEARCH ANALYSIS ===")
print(f"Model: {manifest['model']}")
print(f"Planned episodes: {len(manifest['schedule'])}")
print(f"Recorded episodes: {len(episodes)}")

reports = []

for condition in ["single", "interacting"]:

    group = [
        e for e in episodes
        if e["condition"] == condition
    ]

    reports.append(analyze(group, condition))

overall = analyze(episodes, "overall")

output = {
    "experiment_id": "PILOT-009A",
    "model": manifest["model"],
    "planned_episodes": len(manifest["schedule"]),
    "recorded_episodes": len(episodes),
    "reports": reports,
    "overall": overall
}

path = directory / "analysis.json"

path.write_text(
    json.dumps(output, indent=2)
)

print("\n=== ANALYSIS COMPLETE ===")
print(f"Evidence saved: {path}")
