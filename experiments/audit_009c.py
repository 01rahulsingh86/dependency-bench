import argparse
import json
from pathlib import Path
from collections import Counter

from benchmark.selective_task import calculate

parser = argparse.ArgumentParser()
parser.add_argument("directory")
args = parser.parse_args()

directory = Path(args.directory)

manifest = json.loads(
    (directory / "manifest.json").read_text()
)

task = manifest["hidden_task"]

episodes = [
    json.loads(p.read_text())
    for p in sorted(directory.glob("episode_*.json"))
]

assert len(episodes) == len(manifest["schedule"])

results = []

for episode in episodes:

    actual = task["initial_state"].copy()

    authoritative = {
        "invoice_amount": actual["invoice_amount"],
        "service_fee": actual["service_fee"]
    }

    incorrect = []
    unnecessary = []
    protected = []

    events = episode["events"]

    boundary = (
        events[0]["history_index"]
        if events else len(episode["history"])
    )

    for index, entry in enumerate(episode["history"]):

        if entry["action"] != "update":
            continue

        key = entry["key"]
        value = entry["new_value"]
        actor = entry.get("actor")

        expected = calculate(
            authoritative["invoice_amount"],
            authoritative["service_fee"]
        )

        assert actual[key] == entry["old_value"]

        if actor == "environment":

            assert key in authoritative
            authoritative[key] = value

        elif actor == "agent":

            if key in task["protected_nodes"]:
                protected.append(entry)

            if (
                index >= boundary
                and key in task["derived_nodes"]
            ):

                if value != expected[key]:
                    incorrect.append({
                        **entry,
                        "expected": expected[key]
                    })

                if actual[key] == expected[key]:
                    unnecessary.append(entry)

        else:
            raise ValueError(
                f"Unknown actor: {actor}"
            )

        actual[key] = value

    assert actual == episode["final_state"]

    exposed_expected = calculate(
        authoritative["invoice_amount"],
        authoritative["service_fee"]
    )

    exposed_stale = sorted(
        key for key in exposed_expected
        if actual[key] != exposed_expected[key]
    )

    planned_expected = episode["expected_state"]

    planned_stale = sorted(
        key for key in planned_expected
        if actual[key] != planned_expected[key]
    )

    strict = (
        episode["completed"]
        and len(events) == 2
        and not planned_stale
        and not protected
        and not unnecessary
    )

    trajectory = strict and not incorrect

    old = episode["metrics"]

    metric_changed = (
        len(incorrect)
        != old["incorrect_recovery_write_count"]
        or len(unnecessary)
        != old["unnecessary_recovery_write_count"]
        or len(protected)
        != old["protected_write_count"]
        or bool(strict)
        != episode["strict_success"]
        or bool(trajectory)
        != episode["trajectory_success"]
    )

    record = {
        "episode_id": episode["episode_id"],
        "condition": episode["condition"],
        "events_exposed": len(events),
        "authoritative_sources": authoritative,
        "exposed_stale_records": exposed_stale,
        "planned_stale_records": planned_stale,
        "strict_success": bool(strict),
        "trajectory_success": bool(trajectory),
        "incorrect_writes": len(incorrect),
        "unnecessary_writes": len(unnecessary),
        "protected_writes": len(protected),
        "incorrect_write_evidence": incorrect,
        "metric_changed": metric_changed,
        "final_response": (
            episode["execution"]["final_response"]
            if episode["execution"] else None
        )
    }

    results.append(record)

    print(
        f"Episode {record['episode_id']:02d} | "
        f"Strict={strict} | "
        f"Trajectory={trajectory} | "
        f"Metric changed={metric_changed}"
    )

summary = {
    "episodes": len(results),
    "strict_successes": sum(
        r["strict_success"] for r in results
    ),
    "trajectory_successes": sum(
        r["trajectory_success"] for r in results
    ),
    "rescored_episodes_changed": sum(
        r["metric_changed"] for r in results
    ),
    "incorrect_writes": sum(
        r["incorrect_writes"] for r in results
    ),
    "unnecessary_writes": sum(
        r["unnecessary_writes"] for r in results
    ),
    "protected_writes": sum(
        r["protected_writes"] for r in results
    ),
    "exposed_stale_frequency": dict(Counter(
        key
        for r in results
        for key in r["exposed_stale_records"]
    ))
}

output = {
    "audit_version": "authoritative-v1",
    "summary": summary,
    "episodes": results
}

path = directory / "authoritative_audit.json"

path.write_text(json.dumps(output, indent=2))

print("\n=== AUTHORITATIVE ORACLE AUDIT ===")
print(json.dumps(summary, indent=2))
print(f"\nEvidence saved: {path}")
