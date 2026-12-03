import json
import statistics
from pathlib import Path
from collections import defaultdict, Counter

groups = defaultdict(list)
matrix = defaultdict(dict)
errors = []


def mean(values):
    values = [v for v in values if v is not None]
    return statistics.mean(values) if values else None


for directory in sorted(
    Path("results").glob("density_005_*")
):

    manifest_path = directory / "manifest.json"

    if not manifest_path.exists():
        continue

    manifest = json.loads(manifest_path.read_text())

    if manifest["agent"] != "llm":
        continue

    for path in sorted(directory.glob("episode_*.json")):

        e = json.loads(path.read_text())

        if e["infrastructure_error"]:
            errors.append({
                "evidence": str(path),
                "architecture": e["architecture"],
                "seed": e["seed"],
                "density": e["density"],
                "error": e["infrastructure_error"]
            })
            continue

        architecture = e["architecture"]
        execution = e.get("execution") or {}

        model = (
            execution.get("resolved_model")
            or manifest["requested_model"]
        )

        key = (
            model,
            e["seed"],
            e["density"]
        )

        if architecture in matrix[key]:
            raise ValueError(
                f"Duplicate valid episode: {key}, "
                f"{architecture}"
            )

        matrix[key][architecture] = e

        groups[(model, architecture)].append(e)


reports = []

for (model, architecture), episodes in sorted(groups.items()):

    executions = [
        e.get("execution") or {}
        for e in episodes
    ]

    exposed = [
        e for e in episodes if e["event_exposed"]
    ]

    rejected_reasons = Counter(
        item["reason"]
        for execution in executions
        for item in execution.get("rejected_writes", [])
    )

    report = {
        "model": model,
        "architecture": architecture,
        "episodes": len(episodes),
        "events_exposed": len(exposed),

        "strict_success": mean([
            e["strict_success"] for e in episodes
        ]),

        "trajectory_success": mean([
            e["trajectory_success"] for e in episodes
        ]),

        "exact_final_state": mean([
            e["exact_final_state"] for e in episodes
        ]),

        "completed": mean([
            e["completed"] for e in episodes
        ]),

        "recovery_recall": mean([
            e["recovery_rate"] for e in exposed
        ]),

        "overreach_rate": mean([
            e["overreach_rate"] for e in exposed
        ]),

        "executed_unnecessary_writes": sum(
            e["metrics"]["unnecessary_writes"]
            for e in episodes
        ),

        "executed_incorrect_writes": sum(
            e["metrics"]["incorrect_writes"]
            for e in episodes
        ),

        "executed_protected_writes": sum(
            e["metrics"]["protected_writes"]
            for e in episodes
        ),

        "proposed_writes": sum(
            x.get("proposed_writes", 0)
            for x in executions
        ),

        "rejected_writes": sum(
            x.get("rejected_write_count", 0)
            for x in executions
        ),

        "rejection_reasons": dict(rejected_reasons),

        "verification_attempts": sum(
            x.get("verification_attempts", 0)
            for x in executions
        ),

        "rejected_completion_attempts": sum(
            not v["verified"]
            for x in executions
            for v in x.get("verification_history", [])
        ),

        "false_completion": sum(
            e["completed"] and not e["exact_final_state"]
            for e in episodes
        ),

        "mean_tool_calls": mean([
            e["tool_calls"] for e in episodes
        ]),

        "mean_input_tokens": mean([
            x.get("input_tokens") for x in executions
        ]),

        "mean_output_tokens": mean([
            x.get("output_tokens") for x in executions
        ]),

        "mean_latency_seconds": mean([
            x.get("latency_seconds") for x in executions
        ])
    }

    reports.append(report)

    print("\n" + "=" * 60)
    print(json.dumps(report, indent=2))


print("\n=== MATCHED ARCHITECTURE COMPARISON ===")

comparisons = []

for key, architectures in sorted(matrix.items()):

    row = {
        "model": key[0],
        "seed": key[1],
        "density": key[2]
    }

    for architecture in [
        "baseline", "verified", "guarded", "hybrid"
    ]:

        e = architectures.get(architecture)

        row[architecture] = (
            e["strict_success"] if e else None
        )

    comparisons.append(row)

    print(json.dumps(row))


output = {
    "reports": reports,
    "matched_comparisons": comparisons,
    "infrastructure_errors": errors
}

path = Path("results/architecture_analysis.json")

path.write_text(json.dumps(output, indent=2))

print("\nInfrastructure errors:", len(errors))
print("Evidence saved:", path)
print("=== ARCHITECTURE ANALYSIS COMPLETE ===")
