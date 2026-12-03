import argparse
import json
from pathlib import Path
from collections import Counter, defaultdict
from math import comb

parser = argparse.ArgumentParser()
parser.add_argument("directory")
args = parser.parse_args()

directory = Path(args.directory)

manifest = json.loads(
    (directory / "manifest.json").read_text()
)

episodes = [
    json.loads(path.read_text())
    for path in sorted(directory.glob("episode_*.json"))
]

task = manifest["hidden_task"]

phase_failures = Counter()
unnecessary_records = Counter()
incorrect_records = Counter()
pairs = defaultdict(dict)

audit_results = []

print("\n=== DEPENDENCYBENCH EVIDENCE AUDIT ===")

assert len(episodes) == len(manifest["schedule"])

assert len({
    e["episode_id"] for e in episodes
}) == len(episodes)

for episode in episodes:

    metrics = episode["metrics"]
    events = episode["events"]

    episode_id = episode["episode_id"]
    condition = episode["condition"]

    replay = task["initial_state"].copy()

    for entry in episode["history"]:

        if entry["action"] != "update":
            continue

        key = entry["key"]

        assert replay[key] == entry["old_value"], (
            f"History mismatch in episode {episode_id}: "
            f"{key}"
        )

        replay[key] = entry["new_value"]

    assert replay == episode["final_state"], (
        f"Final state mismatch: episode {episode_id}"
    )

    actual_stale = sorted(
        key for key, value
        in episode["expected_state"].items()
        if replay[key] != value
    )

    assert actual_stale == sorted(
        metrics["remaining_stale"]
    )

    if episode["infrastructure_error"]:
        phase = "infrastructure_error"

    elif len(events) == 0:
        phase = "before_first_event"

    elif len(events) == 1:
        phase = "between_events"

    elif not episode["completed"]:
        phase = "execution_incomplete"

    elif actual_stale:
        phase = "incomplete_final_recovery"

    elif not episode["trajectory_success"]:
        phase = "correct_state_invalid_trajectory"

    else:
        phase = "success"

    phase_failures[phase] += 1

    for entry in metrics["unnecessary_write_evidence"]:
        unnecessary_records[entry["key"]] += 1

    for entry in metrics["incorrect_write_evidence"]:
        incorrect_records[entry["key"]] += 1

    repeat = episode["repeat"]

    assert condition not in pairs[repeat]

    pairs[repeat][condition] = episode

    record = {
        "episode_id": episode_id,
        "repeat": repeat,
        "condition": condition,
        "events_exposed": len(events),
        "phase": phase,
        "strict_success": episode["strict_success"],
        "trajectory_success":
            episode["trajectory_success"],
        "stale_records": actual_stale,
        "event_rounds": [
            e["round"] for e in events
        ]
    }

    audit_results.append(record)

    print(
        f"\nEpisode {episode_id:02d} | "
        f"{condition} | {phase}"
    )

    print(f"  Events: {len(events)}")
    print(f"  Stale records: {actual_stale}")

    if not episode["trajectory_success"]:

        print("  Final response:")

        execution = episode.get("execution")

        if execution:
            print(
                str(execution.get("final_response"))
            )

        for entry in metrics["unnecessary_write_evidence"]:
            print(
                f"  Unnecessary write: "
                f"{entry['key']} "
                f"{entry['old_value']} -> "
                f"{entry['new_value']}"
            )

        for entry in metrics["incorrect_write_evidence"]:
            print(
                f"  Incorrect write: "
                f"{entry['key']} "
                f"actual={entry['new_value']} "
                f"expected={entry['expected']}"
            )


print("\n=== FAILURE PHASES ===")

for key, count in phase_failures.items():
    print(f"{key}: {count}")


print("\n=== UNNECESSARY WRITE FREQUENCY ===")
print(dict(unnecessary_records))

print("\n=== INCORRECT WRITE FREQUENCY ===")
print(dict(incorrect_records))


print("\n=== MATCHED CONDITION COMPARISON ===")

pair_reports = {}

for metric in [
    "strict_success",
    "trajectory_success"
]:

    counts = Counter()

    for repeat, pair in sorted(pairs.items()):

        if set(pair) != {"single", "interacting"}:
            continue

        if any(
            e["infrastructure_error"]
            for e in pair.values()
        ):
            continue

        single = pair["single"][metric]
        interacting = pair["interacting"][metric]

        if single and interacting:
            counts["both_pass"] += 1

        elif single and not interacting:
            counts["single_only"] += 1

        elif interacting and not single:
            counts["interacting_only"] += 1

        else:
            counts["both_fail"] += 1

    b = counts["single_only"]
    c = counts["interacting_only"]

    discordant = b + c

    p_value = min(
        1.0,
        2 * sum(
            comb(discordant, k)
            / 2**discordant
            for k in range(min(b, c) + 1)
        )
    ) if discordant else 1.0

    pair_reports[metric] = {
        **counts,
        "discordant_pairs": discordant,
        "exploratory_mcnemar_p": p_value
    }

    print(f"\n{metric}:")
    print(json.dumps(
        pair_reports[metric], indent=2
    ))


output = {
    "experiment_id": "PILOT-009B",
    "episodes_audited": len(episodes),
    "history_integrity": "PASS",
    "final_state_integrity": "PASS",
    "failure_phases": dict(phase_failures),
    "unnecessary_records": dict(
        unnecessary_records
    ),
    "incorrect_records": dict(
        incorrect_records
    ),
    "matched_comparison": pair_reports,
    "episode_audits": audit_results
}

path = directory / "audit.json"

path.write_text(
    json.dumps(output, indent=2)
)

print("\n=== AUDIT COMPLETE ===")
print("History integrity: PASS")
print("Final state integrity: PASS")
print(f"Evidence saved: {path}")
