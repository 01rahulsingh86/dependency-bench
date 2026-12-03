import os
import sys
import json
import random
import subprocess

from pathlib import Path
from datetime import datetime, timezone

models = [
    "gpt-4.1-mini-2025-04-14",
    "claude-haiku-4-5-20251001",
    "gemini-3.5-flash-lite"
]

schedule = [
    {
        "model": model,
        "condition": condition,
        "seed": 606,
        "density": 25,
        "architecture": "baseline"
    }
    for model in models
    for condition in [
        "silent", "notification", "dynamic"
    ]
]

random.Random(707).shuffle(schedule)

directory = Path("results/campaign_007")
directory.mkdir(parents=True, exist_ok=False)

manifest = {
    "experiment": "DENSITY-007",
    "created_at": datetime.now(
        timezone.utc
    ).isoformat(),
    "evaluator_version": "2.0",
    "schedule_seed": 707,
    "gemini_request_interval": 5,
    "schedule": schedule
}

(directory / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

progress = []

for index, item in enumerate(schedule, 1):

    print(
        f"\n=== EPISODE {index}/9 ===",
        flush=True
    )

    print(json.dumps(item), flush=True)

    environment = os.environ.copy()
    environment["GEMINI_REQUEST_INTERVAL"] = "5"

    start = datetime.now(timezone.utc)

    process = subprocess.run([
        sys.executable,
        "-m", "experiments.density_007",
        "--agent", "llm",
        "--model", item["model"],
        "--architecture", "baseline",
        "--condition", item["condition"],
        "--seeds", "606",
        "--densities", "25"
    ], env=environment)

    progress.append({
        **item,
        "process_exit_code": process.returncode,
        "wall_time_seconds": (
            datetime.now(timezone.utc) - start
        ).total_seconds()
    })

    (directory / "progress.json").write_text(
        json.dumps(progress, indent=2)
    )

    if process.returncode != 0:
        sys.exit(process.returncode)

print("\n=== MATCHED CONTROL CAMPAIGN COMPLETE ===")
print("Processes finished:", len(progress))
