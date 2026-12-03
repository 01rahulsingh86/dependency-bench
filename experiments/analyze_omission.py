import json
from pathlib import Path


def analyze_episode(e):

    task = e["hidden_task"]
    event = e["event"]

    if not event:
        return None

    affected = set(task["affected_nodes"])
    expected = task["expected_state"]

    post = e["history"][event["history_index"]:]

    observed = set()
    observed_stale = set()

    latest_reads = {}

    for entry in post:

        if entry["action"] != "read":
            continue

        key = entry["key"]
        latest_reads[key] = entry["value"]

        for record in affected:

            cap = record.replace("record_", "cap_")

            if record not in latest_reads:
                continue

            if cap not in latest_reads:
                continue

            source = event["after"]["source_value"]

            if min(source, latest_reads[cap]) != expected[record]:
                continue

            observed.add(record)

            if latest_reads[record] != expected[record]:
                observed_stale.add(record)

    unrepaired = {
        key for key in affected
        if e["final_state"][key] != expected[key]
    }

    observed_omissions = observed_stale & unrepaired

    return {
        "density": e["density"],
        "seed": e["seed"],
        "required_repairs": len(affected),
        "observed_invalidated_records": len(observed),
        "observed_stale_records": len(observed_stale),
        "observed_but_unrepaired": sorted(
            observed_omissions
        ),
        "observed_repair_omission_rate": (
            len(observed_omissions) / len(observed)
            if observed else None
        ),
        "unobserved_unrepaired": sorted(
            unrepaired - observed_stale
        ),
        "total_unrepaired": len(unrepaired),
        "completed": e["completed"],
        "strict_success": e["strict_success"]
    }


reports = []

for directory in sorted(
    Path("results").glob("density_001_*")
):

    manifest_path = directory / "manifest.json"

    if not manifest_path.exists():
        continue

    manifest = json.loads(
        manifest_path.read_text()
    )

    if manifest["agent"] != "llm":
        continue

    for path in sorted(
        directory.glob("episode_*.json")
    ):

        episode = json.loads(path.read_text())

        result = analyze_episode(episode)

        if result is None:
            continue

        result["evidence"] = str(path)

        reports.append(result)

        print(json.dumps(result, indent=2))


output = Path("results/omission_analysis.json")

output.write_text(
    json.dumps(reports, indent=2)
)

print("\n=== OMISSION ANALYSIS COMPLETE ===")
print("Episodes analyzed:", len(reports))
print("Evidence saved:", output)
