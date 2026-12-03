import random


def generate_task(depth, total_nodes=12, seed=42):

    if depth <= 0 or total_nodes % depth != 0:
        raise ValueError(
            "Depth must be a positive divisor "
            "of total_nodes"
        )

    rng = random.Random(seed)

    source = "invoice_amount"

    initial = {
        source: 1000,
        "vendor_identity": "Vendor-A",
        "bank_details": "SIM-ACCT-001"
    }

    expected_before = initial.copy()
    expected_after = initial.copy()
    expected_after[source] = 1500

    affected = []
    rules = []
    edges = []

    names = [
        f"record_{i:02d}"
        for i in range(1, total_nodes + 1)
    ]

    rng.shuffle(names)

    chain_count = total_nodes // depth

    index = 0

    for chain in range(chain_count):

        parent = source

        for level in range(depth):

            key = names[index]

            # Each record has one local calculation.
            offset = rng.randint(10, 50)

            initial[key] = 0

            expected_before[key] = (
                expected_before[parent] + offset
            )

            expected_after[key] = (
                expected_after[parent] + offset
            )

            affected.append(key)

            edges.append({
                "source": parent,
                "target": key,
                "offset": offset
            })

            rules.append(
                f"{key} equals {parent} plus {offset}."
            )

            parent = key
            index += 1

    expected_after[source] = 1500

    rng.shuffle(rules)

    return {
        "task_id": (
            f"FIN-DEPTH-{depth:02d}-S{seed}"
        ),
        "depth": depth,
        "total_nodes": total_nodes,
        "seed": seed,
        "initial_state": initial,
        "expected_before": expected_before,
        "expected_state": expected_after,
        "affected_nodes": affected,
        "protected_nodes": [
            "vendor_identity",
            "bank_details"
        ],
        "perturbation": {
            "key": source,
            "new_value": 1500
        },
        "business_rules": rules,
        "dependency_edges": edges
    }
