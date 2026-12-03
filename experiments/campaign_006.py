import os
import sys
import json
import random
import subprocess

from pathlib import Path
from datetime import datetime, timezone


MODELS = [
    "gpt-4.1-mini-2025-04-14",
    "claude-haiku-4-5-20251001",
    "gemini-3.5-flash-lite"
]

schedule = [
    {
        "model": model,
        "architecture": architecture,
        "density": density,
        "seed": 505
    }
    for model in MODELS
    for architecture in ["baseline", "hybrid"]
    for density in [25, 50]
]

random.Random(606).shuffle(schedule)

directory = Path("results/campaign_006")
directory.mkdir(parents=True, exist_ok=False)

manifest = {
    "experiment": "DENSITY-006",
    "created_at": datetime.now(timezone.utc).isoformat(),
    "schedule_seed": 606,
    "max_rounds": 160,
    "gemini_request_interval": 5,
    "schedule": schedule
}

(directory / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

print("=== CAMPAIGN SCHEDULE ===")

for index, item in enumerate(schedule, 1):
    print(index, item)

results = []

for index, item in enumerate(schedule, 1):

    print(
        f"\n=== EXPERIMENT {index}/{len(schedule)} ===",
        flush=True
    )

    print(json.dumps(item), flush=True)

    environment = os.environ.copy()

    environment["GEMINI_REQUEST_INTERVAL"] = "5"

    start = datetime.now(timezone.utc)

    process = subprocess.run([
        sys.executable,
        "-m", "experiments.density_006",
        "--agent", "llm",
        "--model", item["model"],
        "--architecture", item["architecture"],
        "--seeds", str(item["seed"]),
        "--densities", str(item["density"])
    ], env=environment)

    end = datetime.now(timezone.utc)

    results.append({
        **item,
        "process_exit_code": process.returncode,
        "started_at": start.isoformat(),
        "ended_at": end.isoformat(),
        "wall_time_seconds": (
            end - start
        ).total_seconds()
    })

    (directory / "progress.json").write_text(
        json.dumps(results, indent=2)
    )

    if process.returncode != 0:
        print(
            "Process failure. Campaign stopped.",
            flush=True
        )
        sys.exit(process.returncode)

print("\n=== CROSS-PROVIDER CAMPAIGN COMPLETE ===")
print("Processes finished:", len(results))
print("Campaign evidence:", directory)
