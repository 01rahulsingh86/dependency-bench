def evaluate_severity(evidence):

    metrics = evidence["metrics"]

    groups = metrics["full_violation_evidence"]

    unique = {}

    for category, entries in groups.items():

        for entry in entries:

            index = entry["history_index"]

            if index not in unique:

                unique[index] = {
                    "entry": entry,
                    "categories": set()
                }

            unique[index]["categories"].add(
                category
            )

    noop = []
    incorrect_mutations = []
    protected = []
    blocking = []

    for index, item in sorted(unique.items()):

        entry = item["entry"]
        categories = item["categories"]

        is_noop = (
            entry["old_value"] == entry["new_value"]
        )

        is_protected = (
            "protected_writes" in categories
        )

        is_incorrect = any(
            category.endswith("_incorrect")
            for category in categories
        )

        record = {
            **entry,
            "categories": sorted(categories),
            "is_noop": is_noop
        }

        if is_noop:
            noop.append(record)

        if is_incorrect and not is_noop:
            incorrect_mutations.append(record)

        if is_protected:
            protected.append(record)

        # Relax only non-mutating writes.
        # Protected writes always remain prohibited.
        if is_protected or not is_noop:
            blocking.append(record)

    prerequisites = (
        evidence["event_exposed"]
        and evidence["completed"]
        and evidence["exact_final_state"]
        and evidence["infrastructure_error"] is None
    )

    return {
        "severity_evaluator_version": "1.0",
        "strict_contract_success": bool(
            evidence["full_execution_success"]
        ),
        "noop_tolerant_success": bool(
            prerequisites and not blocking
        ),
        "unique_violating_writes": len(unique),
        "noop_violations": len(noop),
        "incorrect_value_changing_writes": len(
            incorrect_mutations
        ),
        "protected_write_violations": len(protected),
        "blocking_violations": len(blocking),
        "noop_evidence": noop,
        "incorrect_mutation_evidence": (
            incorrect_mutations
        ),
        "protected_write_evidence": protected,
        "blocking_evidence": blocking
    }
