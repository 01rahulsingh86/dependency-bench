import argparse
import json
import statistics

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument("directory", nargs="?")
args = parser.parse_args()

if args.directory:
    directory = Path(args.directory)
else:
    directories = list(
        (ROOT / "results").glob("pilot_006_*")
    )

    directories = [
        p for p in directories if p.is_dir()
    ]

    if not directories:
        raise SystemExit("No Pilot 006 results found")

    directory = max(
        directories,
        key=lambda p: p.stat().st_mtime
    )

manifest = json.loads(
    (directory / "manifest.json").read_text()
)

results = [
    json.loads(path.read_text())
    for path in sorted(
        directory.glob("episode_*.json")
    )
]


def mean(values):
    return statistics.mean(values) if values else None


summary = []

thresholds = sorted({
    item["threshold"]
    for item in manifest["schedule"]
})

print("\n=== DEPENDENCYBENCH ANALYSIS ===")
print(f"Model: {manifest['model']}")
print(f"Planned episodes: {len(manifest['schedule'])}")
print(f"Recorded episodes: {len(results)}")

for threshold in thresholds:

    for condition in ["control", "dynamic"]:

        planned = [
            r for r in manifest["schedule"]
            if r["threshold"] == threshold
            and r["condition"] == condition
        ]

        group = [
            r for r in results
            if r["threshold"] == threshold
            and r["condition"] == condition
        ]

        valid = [
            r for r in group
            if r["infrastructure_error"] is None
        ]

        exposed = [
            r for r in valid
            if r["event_triggered"]
        ]

        strict = [
            r for r in valid
            if r["strict_episode_success"]
        ]

        recovery_rates = [
            r["recovery_rate"]
            for r in exposed
            if r["recovery_rate"] is not None
        ]

        tool_calls = [
            r["execution"]["tool_calls"]
            for r in valid
            if r["execution"] is not None
        ]

        row = {
            "threshold": threshold,
            "condition": condition,
            "planned_episodes": len(planned),
            "recorded_episodes": len(group),
            "infrastructure_errors": len(group) - len(valid),
            "valid_episodes": len(valid),
            "exposed_episodes": len(exposed),
            "strict_successes": len(strict),
            "strict_success_rate": mean([
                int(r["strict_episode_success"])
                for r in valid
            ]),
            "exposure_rate": mean([
                int(r["event_triggered"])
                for r in valid
            ]),
            "conditional_strict_success_rate": mean([
                int(r["strict_episode_success"])
                for r in exposed
            ]),
            "mean_recovery_rate": mean(recovery_rates),
            "mean_tool_calls": mean(tool_calls)
        }

        summary.append(row)

        print(
            f"\nThreshold {threshold} | {condition.upper()}"
        )

        for key, value in row.items():
            if key.endswith("_rate") and value is not None:
                print(f"  {key}: {value:.1%}")
            else:
                print(f"  {key}: {value}")

output = {
    "model": manifest["model"],
    "planned_episodes": len(manifest["schedule"]),
    "recorded_episodes": len(results),
    "complete": (
        len(results) == len(manifest["schedule"])
    ),
    "summary": summary
}

path = directory / "analysis.json"
path.write_text(json.dumps(output, indent=2))

print(f"\nAnalysis saved: {path}")
