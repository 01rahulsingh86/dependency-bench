import os
import sys
import json
import hashlib
import subprocess

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path("results")
DIRECTORY = ROOT / "campaign_008"

PROTOCOL = Path(
    "docs/confirmatory_schedule_v1.json"
)

INTEGRITY = Path(
    "docs/confirmatory_integrity_v1.json"
)


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(path.read_text())


def save_json(path, data):

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=2)
    )

    temporary.replace(path)


def verify_integrity():

    manifest = read_json(INTEGRITY)

    for filename, expected in manifest["files"].items():

        path = Path(filename)

        actual = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        if actual != expected:

            raise RuntimeError(
                f"Integrity mismatch: {filename}"
            )

    print("Implementation integrity: PASS")


def episode_key(item):

    return (
        item["model"],
        item["architecture"],
        item["seed"],
        item["density"]
    )


def validate_symbolic():

    validated = set()

    for directory in ROOT.glob("density_008_*"):

        manifest = read_json(
            directory / "manifest.json"
        )

        if manifest["agent"] != "symbolic":
            continue

        for path in directory.glob("episode_*.json"):

            e = read_json(path)

            assert e["full_execution_success"], path
            assert e["exact_final_state"], path
            assert e["infrastructure_error"] is None, path

            validated.add(
                (e["seed"], e["density"])
            )

    expected = {
        (e["seed"], e["density"])
        for e in read_json(PROTOCOL)["schedule"]
    }

    assert validated == expected

    print("Symbolic validation: PASS")
    print("Validated tasks:", len(validated))


def discover_evidence():

    records = {}

    for directory in sorted(
        ROOT.glob("density_008_*")
    ):

        manifest_path = directory / "manifest.json"

        if not manifest_path.exists():
            continue

        manifest = read_json(manifest_path)

        if manifest["agent"] != "llm":
            continue

        for path in directory.glob("episode_*.json"):

            e = read_json(path)
            execution = e.get("execution") or {}

            item = {
                "model": manifest["requested_model"],
                "architecture": e["architecture"],
                "seed": e["seed"],
                "density": e["density"],
                "status": execution.get("status"),
                "full_execution_success":
                    e["full_execution_success"],
                "infrastructure_error":
                    e["infrastructure_error"],
                "evidence": str(path)
            }

            key = episode_key(item)

            records.setdefault(key, []).append(item)

    return records


def main():

    verify_integrity()
    validate_symbolic()

    protocol = read_json(PROTOCOL)
    schedule = protocol["schedule"]

    assert len(schedule) == 60

    DIRECTORY.mkdir(
        parents=True, exist_ok=True
    )

    save_json(
        DIRECTORY / "schedule.json",
        protocol
    )

    for index, item in enumerate(schedule, 1):

        key = episode_key(item)

        while True:

            evidence = discover_evidence()
            attempts = evidence.get(key, [])

            valid = [
                e for e in attempts
                if e["infrastructure_error"] is None
            ]

            if len(valid) > 1:
                raise RuntimeError(
                    f"Duplicate evaluable result: {key}"
                )

            if valid:

                print(
                    f"[{index}/60] Already evaluated:",
                    key,
                    flush=True
                )
                break

            if len(attempts) >= 2:

                print(
                    "Infrastructure retries exhausted:",
                    key,
                    flush=True
                )
                break

            verify_integrity()

            print(
                f"\n=== CONDITION {index}/60 ===",
                flush=True
            )

            print(json.dumps(item), flush=True)

            print(
                "Attempt:", len(attempts) + 1,
                flush=True
            )

            environment = os.environ.copy()

            environment["GEMINI_REQUEST_INTERVAL"] = str(
                protocol["gemini_request_interval"]
            )

            command = [
                sys.executable,
                "-m", "experiments.density_008",
                "--agent", "llm",
                "--model", item["model"],
                "--architecture", item["architecture"],
                "--seeds", str(item["seed"]),
                "--densities", str(item["density"])
            ]

            started = now()

            process = subprocess.run(
                command,
                env=environment
            )

            new_evidence = discover_evidence()

            entry = {
                "condition": item,
                "started_at": started,
                "ended_at": now(),
                "exit_code": process.returncode,
                "recorded_attempts":
                    new_evidence.get(key, [])
            }

            with (
                DIRECTORY / "execution_log.jsonl"
            ).open("a") as log:

                log.write(json.dumps(entry) + "\n")

            if process.returncode != 0:
                raise RuntimeError(
                    "Process failure. Inspect before resuming."
                )

            if len(new_evidence.get(key, [])) != (
                len(attempts) + 1
            ):
                raise RuntimeError(
                    "Expected exactly one new evidence file."
                )

        evidence = discover_evidence()

        save_json(
            DIRECTORY / "progress.json",
            {
                "updated_at": now(),
                "conditions_with_evidence": len(evidence),
                "total_attempts": sum(
                    len(v) for v in evidence.values()
                ),
                "planned_conditions": 60
            }
        )

    verify_integrity()

    print("\n=== DENSITY-008 CAMPAIGN FINISHED ===")
    print("Review progress and unresolved failures.")


if __name__ == "__main__":
    main()
