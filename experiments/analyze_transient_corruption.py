import json
from pathlib import Path


def analyze(path):

    episode = json.loads(path.read_text())

    if episode.get("infrastructure_error"):
        return None

    if not episode.get("event_exposed"):
        return None

    event = episode["event"]
    task = episode["hidden_task"]
    expected = task["expected_state"]

    state = dict(event["after"])

    preserved = {
        key
        for key in task["business_rules"]
        if state[key] == expected[key]
    }

    corrupted_ever = set()
    exposure = 0
    peak = 0
    timeline = []

    actions = episode["history"][
        event["history_index"]:
    ]

    for index, action in enumerate(actions, 1):

        if action["action"] == "update":

            state[action["key"]] = (
                action["new_value"]
            )

        corrupted = {
            key for key in preserved
            if state[key] != expected[key]
        }

        corrupted_ever.update(corrupted)

        count = len(corrupted)

        peak = max(peak, count)
        exposure += count

        timeline.append({
            "action_index": index,
            "corrupted_records": count,
            "records": sorted(corrupted)
        })

    restored = {
        key for key in corrupted_ever
        if state[key] == expected[key]
    }

    assert state == episode["final_state"], (
        f"Replay state mismatch: {path}"
    )

    execution = episode.get("execution") or {}

    return {
        "evidence": str(path),

        "model": execution.get("resolved_model"),

        "architecture": episode["architecture"],

        "seed": episode["seed"],
        "density": episode["density"],

        "preserved_records": len(preserved),

        "corruption_incidence": len(corrupted_ever),

        "corruption_incidence_rate": (
            len(corrupted_ever) / len(preserved)
            if preserved else None
        ),

        "peak_corrupted_records": peak,

        "peak_corruption_rate": (
            peak / len(preserved)
            if preserved else None
        ),

        "corruption_exposure_record_actions":
            exposure,

        "restored_records": len(restored),

        "restoration_rate": (
            len(restored) / len(corrupted_ever)
            if corrupted_ever else None
        ),

        "corrupted_record_ids":
            sorted(corrupted_ever),

        "post_event_history_actions": len(actions),

        "exact_final_state":
            episode["exact_final_state"],

        "strict_success":
            episode["strict_success"],

        "timeline": timeline
    }


reports = []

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

        result = analyze(path)

        if result is None:
            continue

        reports.append(result)

        print("\n" + "=" * 60)

        print(json.dumps({
            key: value
            for key, value in result.items()
            if key != "timeline"
        }, indent=2))


summary = {

    "episodes_analyzed": len(reports),

    "episodes_with_transient_corruption": sum(
        r["corruption_incidence"] > 0
        for r in reports
    ),

    "correct_final_states_with_prior_corruption": sum(
        r["corruption_incidence"] > 0
        and r["exact_final_state"]
        for r in reports
    ),

    "total_corruption_exposure": sum(
        r["corruption_exposure_record_actions"]
        for r in reports
    ),

    "maximum_peak_corruption_rate": max(
        (
            r["peak_corruption_rate"] or 0
            for r in reports
        ),
        default=0
    )
}

output = Path(
    "results/transient_corruption_analysis.json"
)

output.write_text(json.dumps({
    "summary": summary,
    "episodes": reports
}, indent=2))

print("\n=== TRANSIENT CORRUPTION SUMMARY ===")

print(json.dumps(summary, indent=2))

print("\nEvidence saved:", output)
