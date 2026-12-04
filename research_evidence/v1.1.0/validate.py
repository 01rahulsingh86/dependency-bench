import json
from pathlib import Path
from collections import Counter
from math import comb

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


historical = load("historical_severity.json")
pilot = load("exploratory_pilot.json")
diagnostic = load("schema_diagnostic.json")
integrity = load("evidence_integrity.json")

episodes = historical["episodes"]

assert len(episodes) == 60

baseline = [
    r for r in episodes
    if r["architecture"] == "baseline"
]

hybrid = [
    r for r in episodes
    if r["architecture"] == "hybrid"
]

assert len(baseline) == len(hybrid) == 30

print("\n=== PRIMARY RESEARCH RESULTS ===")

for label, field in [
    ("Strict", "strict_contract_success"),
    ("No-op tolerant", "noop_tolerant_success")
]:
    b = sum(r[field] for r in baseline)
    h = sum(r[field] for r in hybrid)

    print(f"\n{label}")
    print(f"Baseline: {b}/30")
    print(f"Hybrid: {h}/30")
    print(f"Difference: {(h-b)/30*100:.1f} pp")

assert sum(r["strict_contract_success"]
           for r in baseline) == 15

assert sum(r["strict_contract_success"]
           for r in hybrid) == 30

assert sum(r["noop_tolerant_success"]
           for r in baseline) == 27

assert sum(r["noop_tolerant_success"]
           for r in hybrid) == 30


# Matched comparisons

def key(row):
    return row["model"], row["seed"], row["density"]


bmap = {key(r): r for r in baseline}
hmap = {key(r): r for r in hybrid}

assert len(bmap) == len(hmap) == 30
assert bmap.keys() == hmap.keys()

for field in [
    "strict_contract_success",
    "noop_tolerant_success"
]:
    differences = [
        int(hmap[k][field]) - int(bmap[k][field])
        for k in bmap
    ]

    counts = Counter(differences)

    improved = counts[1]
    regressed = counts[-1]
    tied = counts[0]

    n = improved + regressed

    p = min(
        1.0,
        2 * sum(
            comb(n, i)
            for i in range(min(improved, regressed) + 1)
        ) / 2**n
    )

    print("\nEndpoint:", field)
    print("Improved:", improved)
    print("Tied:", tied)
    print("Regressed:", regressed)
    print("Exact paired sign-test p:", p)

    if field == "noop_tolerant_success":
        assert (improved, tied, regressed) == (3, 27, 0)
        assert p == 0.25

print("\nNote: sign tests assume independent discordant")
print("pairs; shared task seeds limit this assumption.")


# Violation severity

print("\n=== VIOLATION SEVERITY ===")

fields = {
    "redundant_correct_value_rewrites": 176,
    "stale_value_rewrites": 5,
    "incorrect_value_changing_writes": 1
}

for field, expected in fields.items():
    observed = sum(r[field] for r in baseline)
    assert observed == expected
    print(field, ":", observed)

assert sum(
    r["unique_violating_writes"]
    for r in baseline
) == 182


# Exploratory pilot

print("\n=== EXPLORATORY PILOT ===")

attempts = pilot["attempts"]

assert len(attempts) == 8

for field, expected in {
    "input_tokens": 4306542,
    "output_tokens": 49807,
    "requests": 748
}.items():
    observed = sum(r[field] for r in attempts)
    assert observed == expected
    print(field, ":", observed)


# Schema diagnostics

print("\n=== SCHEMA DIAGNOSTIC ===")

probes = diagnostic["probes"]

assert len(probes) == 9

for config in sorted(
    set(r["configuration"] for r in probes)
):
    rows = [
        r for r in probes
        if r["configuration"] == config
    ]

    successes = sum(r["success"] for r in rows)

    assert len(rows) == 3
    assert successes == (
        3 if config == "C_integer_only" else 0
    )

    print(config, f"{successes}/{len(rows)}")


# Provenance metadata

assert len(
    integrity["original_evidence_hashes"]
) == 101

print("\nOriginal evidence hashes: 101")
print("Raw evidence verification: outside public scope")
print("API requests made by validator: 0")

print("\nPUBLIC RESEARCH VALIDATION: PASS")
