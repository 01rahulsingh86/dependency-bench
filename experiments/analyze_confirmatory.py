import json
import random
import statistics

from pathlib import Path
from collections import defaultdict, Counter

from experiments.campaign_008 import (
    verify_integrity,
    discover_evidence,
    episode_key
)


verify_integrity()

protocol = json.loads(
    Path(
        "docs/confirmatory_schedule_v1.json"
    ).read_text()
)

schedule = protocol["schedule"]
evidence = discover_evidence()

planned_keys = {
    episode_key(item)
    for item in schedule
}

assert len(planned_keys) == 60

assert not set(evidence) - planned_keys, (
    "Unexpected experimental conditions found"
)

selected = {}
attempts = []
missing = []
groups = defaultdict(list)


for item in schedule:

    key = episode_key(item)

    records = evidence.get(key, [])

    for record in records:

        attempts.append(record)

    valid = [
        r for r in records
        if r["infrastructure_error"] is None
    ]

    assert len(valid) <= 1, (
        f"Duplicate evaluable result: {key}"
    )

    if not valid:

        missing.append(item)
        continue

    record = valid[0]

    episode = json.loads(
        Path(record["evidence"]).read_text()
    )

    metrics = episode["metrics"]
    execution = episode.get("execution") or {}

    row = {
        **record,

        "exact_final_state":
            episode["exact_final_state"],

        "completed":
            episode["completed"],

        "recovery_rate":
            episode["recovery_rate"],

        "overreach_rate":
            episode["overreach_rate"],

        "unnecessary_writes":
            metrics["all_phase_unnecessary_writes"],

        "incorrect_writes":
            metrics["all_phase_incorrect_writes"],

        "protected_writes":
            metrics["all_phase_protected_writes"],

        "rejected_writes":
            execution.get("rejected_write_count", 0),

        "rejected_completions": sum(
            not v["verified"]
            for v in execution.get(
                "verification_history", []
            )
        ),

        "tool_calls":
            execution.get("tool_calls"),

        "input_tokens":
            execution.get("input_tokens"),

        "output_tokens":
            execution.get("output_tokens"),

        "latency_seconds":
            execution.get("latency_seconds")
    }

    selected[key] = row

    groups[
        (row["model"], row["architecture"])
    ].append(row)


def mean(values):

    values = [
        v for v in values
        if v is not None
    ]

    return (
        statistics.mean(values)
        if values else None
    )


def summarize(rows):

    return {
        "episodes": len(rows),

        "successes": sum(
            r["full_execution_success"]
            for r in rows
        ),

        "success_rate": mean([
            r["full_execution_success"]
            for r in rows
        ]),

        "exact_final_state_rate": mean([
            r["exact_final_state"]
            for r in rows
        ]),

        "mean_recovery_rate": mean([
            r["recovery_rate"]
            for r in rows
        ]),

        "mean_overreach_rate": mean([
            r["overreach_rate"]
            for r in rows
        ]),

        "unnecessary_writes": sum(
            r["unnecessary_writes"]
            for r in rows
        ),

        "incorrect_writes": sum(
            r["incorrect_writes"]
            for r in rows
        ),

        "protected_writes": sum(
            r["protected_writes"]
            for r in rows
        ),

        "rejected_writes": sum(
            r["rejected_writes"] or 0
            for r in rows
        ),

        "rejected_completions": sum(
            r["rejected_completions"]
            for r in rows
        ),

        "mean_tool_calls": mean([
            r["tool_calls"]
            for r in rows
        ]),

        "mean_input_tokens": mean([
            r["input_tokens"]
            for r in rows
        ]),

        "mean_output_tokens": mean([
            r["output_tokens"]
            for r in rows
        ])
    }


# Per-model results

model_reports = []

for (model, architecture), rows in sorted(
    groups.items()
):

    report = {
        "model": model,
        "architecture": architecture,
        **summarize(rows)
    }

    model_reports.append(report)

    print("\n" + "=" * 60)
    print(json.dumps(report, indent=2))


# Matched architecture comparisons

pairs = []
missing_pairs = []

for model in protocol["models"]:

    for seed in protocol["task_seeds"]:

        for density in [25, 50]:

            baseline = selected.get(
                (model, "baseline", seed, density)
            )

            hybrid = selected.get(
                (model, "hybrid", seed, density)
            )

            if baseline is None or hybrid is None:

                missing_pairs.append({
                    "model": model,
                    "seed": seed,
                    "density": density
                })

                continue

            b = int(
                baseline["full_execution_success"]
            )

            h = int(
                hybrid["full_execution_success"]
            )

            pairs.append({
                "model": model,
                "seed": seed,
                "density": density,
                "baseline_success": b,
                "hybrid_success": h,
                "difference": h - b
            })


pair_counts = Counter()

for p in pairs:

    b = p["baseline_success"]
    h = p["hybrid_success"]

    if h > b:
        pair_counts["hybrid_improvement"] += 1

    elif h < b:
        pair_counts["hybrid_regression"] += 1

    elif h == 1:
        pair_counts["both_success"] += 1

    else:
        pair_counts["both_failure"] += 1


# Seed-cluster bootstrap

clusters = defaultdict(list)

for pair in pairs:

    clusters[pair["seed"]].append(
        pair["difference"]
    )

seed_effects = {
    seed: mean(values)
    for seed, values in clusters.items()
}

rng = random.Random(80808)

bootstrap = []
cluster_ids = list(clusters)

if cluster_ids:

    for _ in range(10000):

        sampled_seeds = rng.choices(
            cluster_ids,
            k=len(cluster_ids)
        )

        sampled_differences = [
            difference
            for seed in sampled_seeds
            for difference in clusters[seed]
        ]

        bootstrap.append(
            mean(sampled_differences)
        )

    bootstrap.sort()

    interval = [
        bootstrap[int(0.025 * 9999)],
        bootstrap[int(0.975 * 9999)]
    ]

else:

    interval = None


# Overall architecture results

architecture_reports = {}

for architecture in ["baseline", "hybrid"]:

    rows = [
        row for row in selected.values()
        if row["architecture"] == architecture
    ]

    architecture_reports[architecture] = (
        summarize(rows)
    )


# Attempt accounting

infrastructure_failures = sum(
    a["infrastructure_error"] is not None
    for a in attempts
)

protocol_failures = sum(
    a["infrastructure_error"] is None
    and a["status"]
    == "parallel_tool_protocol_violation"
    for a in attempts
)


summary = {
    "planned_conditions": 60,

    "total_recorded_attempts":
        len(attempts),

    "evaluable_conditions":
        len(selected),

    "infrastructure_failed_attempts":
        infrastructure_failures,

    "protocol_failures":
        protocol_failures,

    "unresolved_conditions":
        len(missing),

    "matched_pairs":
        len(pairs),

    "missing_pairs":
        len(missing_pairs),

    "pair_outcomes":
        dict(pair_counts),

    "matched_baseline_success_rate": mean([
        p["baseline_success"]
        for p in pairs
    ]),

    "matched_hybrid_success_rate": mean([
        p["hybrid_success"]
        for p in pairs
    ]),

    "paired_success_difference": mean([
        p["difference"]
        for p in pairs
    ]),

    "seed_cluster_bootstrap_95_interval":
        interval,

    "seed_level_effects":
        seed_effects,

    "architecture_reports":
        architecture_reports
}


output = Path(
    "results/confirmatory_analysis_v1.json"
)

output.write_text(json.dumps({
    "experiment": "DENSITY-008",
    "summary": summary,
    "model_reports": model_reports,
    "pairs": pairs,
    "missing_pairs": missing_pairs,
    "missing_conditions": missing,
    "attempts": attempts,
    "episodes": list(selected.values())
}, indent=2))

print("\n=== PROSPECTIVE REPLICATION SUMMARY ===")

print(json.dumps(summary, indent=2))

print("\nEvidence saved:", output)
print("=== ANALYSIS COMPLETE ===")
