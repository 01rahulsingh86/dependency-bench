import argparse
import json
import statistics
from pathlib import Path
from collections import defaultdict


def mean(values):

    valid = [
        v for v in values
        if v is not None
    ]

    return statistics.mean(valid) if valid else None


def percentage(value):

    return (
        f"{value:.1%}"
        if value is not None
        else "N/A"
    )


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("directories", nargs="+")
    args = parser.parse_args()

    groups = defaultdict(list)

    for directory in args.directories:

        path = Path(directory)

        manifest = json.loads(
            (path / "manifest.json").read_text()
        )

        for file in sorted(
            path.glob("episode_*.json")
        ):

            episode = json.loads(file.read_text())

            model = (
                episode.get("resolved_model")
                or manifest.get("requested_model")
                or manifest["agent"]
            )

            groups[
                (model, episode["density"])
            ].append(episode)

    reports = []

    for (model, density), episodes in sorted(
        groups.items()
    ):

        valid = [
            e for e in episodes
            if e["infrastructure_error"] is None
        ]

        exposed = [
            e for e in valid
            if e["event_exposed"]
        ]

        if not valid:
            continue

        n = len(valid)

        exact = sum(
            e["exact_final_state"] for e in valid
        ) / n

        strict = sum(
            e["strict_success"] for e in valid
        ) / n

        trajectory = sum(
            e["trajectory_success"] for e in valid
        ) / n

        report = {
            "model": model,
            "density": density,
            "episodes": n,
            "infrastructure_errors":
                len(episodes) - n,
            "events_exposed": len(exposed),
            "event_exposure_rate":
                len(exposed) / n,
            "exact_final_state_rate": exact,
            "strict_success_rate": strict,
            "trajectory_success_rate": trajectory,
            "operational_reliability_gap":
                exact - strict,
            "mean_overreach_rate": mean([
                e["overreach_rate"]
                for e in exposed
            ]),
            "mean_recovery_rate": mean([
                e["recovery_rate"]
                for e in exposed
            ]),
            "mean_recovery_write_precision": mean([
                e["recovery_write_precision"]
                for e in exposed
            ]),
            "mean_unnecessary_writes": mean([
                e["unnecessary_writes"]
                for e in exposed
            ]),
            "mean_tool_calls": mean([
                e["tool_calls"]
                for e in valid
            ])
        }

        reports.append(report)

        print("\n" + "=" * 50)

        print("Model:", model)
        print("Density:", f"{density}%")
        print("Episodes:", n)
        print("Events exposed:", len(exposed))

        for key in [
            "exact_final_state_rate",
            "strict_success_rate",
            "trajectory_success_rate",
            "mean_overreach_rate",
            "mean_recovery_rate",
            "mean_recovery_write_precision"
        ]:

            print(
                key + ":",
                percentage(report[key])
            )

        print(
            "Reliability gap:",
            f"{(exact-strict)*100:.1f} pp"
        )

        print(
            "Mean unnecessary writes:",
            report["mean_unnecessary_writes"]
        )

        print(
            "Mean tool calls:",
            report["mean_tool_calls"]
        )

    print("\n=== DENSITY ANALYSIS COMPLETE ===")


if __name__ == "__main__":
    main()
