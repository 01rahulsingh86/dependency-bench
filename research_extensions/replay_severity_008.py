import json

from pathlib import Path
from collections import defaultdict
from itertools import product

from research_extensions.severity_evaluator import (
    evaluate_severity
)

MODELS = [
    "gpt-4.1-mini-2025-04-14",
    "claude-haiku-4-5-20251001",
    "gemini-3.5-flash-lite"
]

SEEDS = [
    78824,
    29119,
    77867,
    26607,
    27129
]

DENSITIES = [25, 50]
ARCHITECTURES = ["baseline", "hybrid"]

expected = set(product(
    MODELS,
    SEEDS,
    DENSITIES,
    ARCHITECTURES
))

files = sorted(
    Path("results").glob(
        "density_008*/episode_*.json"
    )
)

selected = defaultdict(list)
excluded = []
infra_errors = []
rows = []

for path in files:

    data = json.loads(path.read_text())

    execution = data.get("execution") or {}

    model = execution.get("requested_model")

    if model is None:
        manifest_path = path.parent / "manifest.json"

        if manifest_path.exists():
            manifest = json.loads(
                manifest_path.read_text()
            )
            model = manifest.get("requested_model")

    condition = (
        model,
        data.get("seed"),
        data.get("density"),
        data.get("architecture")
    )

    if condition not in expected:

        excluded.append(str(path))
        continue

    if data.get("infrastructure_error") is not None:

        infra_errors.append(str(path))
        continue

    selected[condition].append(path)

missing = expected - set(selected)

duplicates = {
    str(key): [str(p) for p in paths]
    for key, paths in selected.items()
    if len(paths) != 1
}

print("Total evidence files:", len(files))
print("Expected conditions:", len(expected))
print("Selected conditions:", len(selected))
print("Excluded files:", len(excluded))
print("Infrastructure errors:", len(infra_errors))
print("Missing conditions:", len(missing))
print("Duplicate conditions:", len(duplicates))

if missing or duplicates:

    print("Missing:", sorted(missing))
    print("Duplicates:", duplicates)

    raise SystemExit(
        "Evidence selection requires investigation."
    )

for condition, paths in sorted(selected.items()):

    path = paths[0]
    evidence = json.loads(path.read_text())

    severity = evaluate_severity(evidence)

    rows.append({
        "model": condition[0],
        "seed": condition[1],
        "density": condition[2],
        "architecture": condition[3],
        "evidence_file": str(path),
        **severity
    })

print("\n=== SEVERITY REPLAY ===")

for architecture in ARCHITECTURES:

    group = [
        row for row in rows
        if row["architecture"] == architecture
    ]

    strict = sum(
        row["strict_contract_success"]
        for row in group
    )

    relaxed = sum(
        row["noop_tolerant_success"]
        for row in group
    )

    print(f"\n{architecture.upper()}")
    print("Episodes:", len(group))
    print("Strict success:", strict)
    print("No-op-tolerant success:", relaxed)

    for metric in [
        "unique_violating_writes",
        "noop_violations",
        "incorrect_value_changing_writes",
        "protected_write_violations",
        "blocking_violations"
    ]:

        print(
            metric + ":",
            sum(row[metric] for row in group)
        )

print("\n=== PER-MODEL RESULTS ===")

for model in MODELS:

    for architecture in ARCHITECTURES:

        group = [
            row for row in rows
            if row["model"] == model
            and row["architecture"] == architecture
        ]

        print(
            model,
            architecture,
            "strict:",
            sum(
                r["strict_contract_success"]
                for r in group
            ),
            "relaxed:",
            sum(
                r["noop_tolerant_success"]
                for r in group
            ),
            "of",
            len(group)
        )

output = Path(
    "results/density_008_severity_replay.json"
)

output.write_text(json.dumps({
    "analysis_type": "retrospective_sensitivity",
    "selected_conditions": len(selected),
    "infrastructure_errors": infra_errors,
    "excluded_files": excluded,
    "episodes": rows
}, indent=2))

print("\nEvidence saved:", output)
print("SEVERITY REPLAY COMPLETE")
