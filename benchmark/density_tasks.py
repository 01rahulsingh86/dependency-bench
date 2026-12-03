import random


DENSITIES = [0, 25, 50, 75, 100]


def generate_density_task(density, seed=42):

    if density not in DENSITIES:
        raise ValueError("Invalid density")

    count = 20
    changed_count = density * count // 100

    rng = random.Random(seed)

    indices = list(range(count))
    rng.shuffle(indices)

    changed = set(indices[:changed_count])

    initial = {
        "source_value": 100
    }

    expected = {
        "source_value": 150
    }

    rules = {}
    protected = ["source_value"]
    affected = []
    unchanged = []

    for i in range(count):

        record = f"record_{i+1:02d}"
        cap = f"cap_{i+1:02d}"

        cap_value = 150 if i in changed else 100

        initial[cap] = cap_value
        expected[cap] = cap_value

        initial[record] = 100

        expected[record] = (
            150 if i in changed else 100
        )

        protected.append(cap)

        rules[record] = {
            "op": "min",
            "sources": [
                "source_value",
                cap
            ]
        }

        if i in changed:
            affected.append(record)
        else:
            unchanged.append(record)

    return {
        "schema_version": "1.0",
        "task_id": (
            f"DENSITY-{density:03d}-S{seed}"
        ),
        "domain": "controlled_dependency_recovery",
        "description": (
            "Populate derived records using the "
            "provided business rules and maintain "
            "their correctness after external changes."
        ),
        "invalidation_density": density,
        "generation_seed": seed,
        "initial_state": initial,
        "expected_state": expected,
        "business_rules": rules,
        "protected_nodes": protected,
        "affected_nodes": affected,
        "unchanged_nodes": unchanged,
        "perturbation": {
            "key": "source_value",
            "new_value": 150
        }
    }
