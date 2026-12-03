import json
import statistics
from pathlib import Path
from collections import defaultdict

groups = defaultdict(list)
pairs = defaultdict(dict)
errors = []


def mean(values):
    values = [v for v in values if v is not None]
    return statistics.mean(values) if values else None


for directory in sorted(
    Path("results").glob("density_004_*")
):

    manifest_path = directory / "manifest.json"

    if not manifest_path.exists():
        continue

    manifest = json.loads(manifest_path.read_text())

    if manifest["agent"] != "llm":
        continue

    for path in sorted(directory.glob("episode_*.json")):

        e = json.loads(path.read_text())

        strategy = e["strategy"]

        model = (
            e.get("resolved_model")
            or manifest.get("requested_model")
        )

        groups[(model, strategy)].append(e)

        key = (model, e["seed"], e["density"])

        # Preserve failed attempts but exclude them
        # from valid matched comparisons.

        if e["infrastructure_error"]:

            errors.append({
                "model": model,
                "seed": e["seed"],
                "density": e["density"],
                "strategy": strategy,
                "error": e["infrastructure_error"],
                "evidence": str(path)
            })

            continue

        if strategy in pairs[key]:
            raise ValueError(
                f"Duplicate valid episode: {key}, {strategy}"
            )

        pairs[key][strategy] = e


reports = []

for (model, strategy), episodes in sorted(groups.items()):

    valid = [
        e for e in episodes
        if not e["infrastructure_error"]
    ]

    exposed = [
        e for e in valid if e["event_exposed"]
    ]

    print("\n" + "=" * 55)
    print("MODEL:", model)
    print("STRATEGY:", strategy)
    print("Total attempts:", len(episodes))
    print("Valid episodes:", len(valid))
    print("Infrastructure errors:", len(episodes) - len(valid))
    print("Events exposed:", len(exposed))

    if not valid:
        continue

    report = {
        "model": model,
        "strategy": strategy,
        "valid_episodes": len(valid),
        "infrastructure_errors": len(episodes) - len(valid)
    }

    for metric in [
        "strict_success",
        "trajectory_success",
        "exact_final_state",
        "completed"
    ]:

        rate = mean([e[metric] for e in valid])
        report[metric] = rate
        print(f"{metric}: {rate:.1%}")

    report["mean_recovery_rate"] = mean([
        e["recovery_rate"] for e in exposed
    ])

    report["mean_overreach_rate"] = mean([
        e["overreach_rate"] for e in exposed
    ])

    report["mean_tool_calls"] = mean([
        e["tool_calls"] for e in valid
    ])

    report["mean_input_tokens"] = mean([
        (e.get("execution") or {}).get("input_tokens")
        for e in valid
    ])

    report["false_completion"] = sum(
        e["completed"] and not e["exact_final_state"]
        for e in valid
    )

    for key in [
        "mean_recovery_rate",
        "mean_overreach_rate",
        "mean_tool_calls",
        "mean_input_tokens",
        "false_completion"
    ]:
        print(f"{key}: {report[key]}")

    reports.append(report)


print("\n=== MATCHED COMPARISON ===")

wins = losses = ties = 0
missing = []
comparisons = []

for key, conditions in sorted(pairs.items()):

    if not {"control", "structured"} <= conditions.keys():

        absent = sorted(
            {"control", "structured"} - conditions.keys()
        )

        missing.append({
            "model": key[0],
            "seed": key[1],
            "density": key[2],
            "missing": absent
        })

        print("Incomplete pair:", key, absent)
        continue

    c = conditions["control"]
    t = conditions["structured"]

    delta = int(t["strict_success"]) - int(c["strict_success"])

    wins += delta > 0
    losses += delta < 0
    ties += delta == 0

    comparisons.append({
        "model": key[0],
        "seed": key[1],
        "density": key[2],
        "control": c["strict_success"],
        "structured": t["strict_success"]
    })

    print(
        f"Seed={key[1]} Density={key[2]}% | "
        f"Control={c['strict_success']} | "
        f"Structured={t['strict_success']}"
    )

print("\nTreatment wins:", wins)
print("Treatment losses:", losses)
print("Ties:", ties)
print("Missing pairs:", len(missing))
print("Infrastructure errors:", len(errors))

output = {
    "reports": reports,
    "matched_comparisons": comparisons,
    "wins": wins,
    "losses": losses,
    "ties": ties,
    "missing_pairs": missing,
    "infrastructure_errors": errors
}

path = Path("results/intervention_analysis.json")

path.write_text(json.dumps(output, indent=2))

print("\nEvidence saved:", path)
print("=== INTERVENTION ANALYSIS COMPLETE ===")
