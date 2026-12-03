def evaluate_task(environment, task):

    final = environment.snapshot()
    expected = task["expected_state"]

    affected = set(task["affected_nodes"])
    unchanged = set(task["unchanged_nodes"])
    protected = set(task["protected_nodes"])

    history = environment.get_history()

    writes = [
        entry for entry in history
        if entry["action"] == "update"
        and entry.get("actor") == "agent"
    ]

    stale = sorted(
        key for key in expected
        if final[key] != expected[key]
    )

    repaired = {
        key for key in affected
        if final[key] == expected[key]
    }

    modified = {
        entry["key"] for entry in writes
    }

    unnecessary = [
        entry for entry in writes
        if entry["key"] not in affected
        or entry["old_value"] == entry["new_value"]
    ]

    protected_writes = [
        entry for entry in writes
        if entry["key"] in protected
    ]

    incorrect_writes = [
        entry for entry in writes
        if entry["new_value"]
        != expected[entry["key"]]
    ]

    exact = final == expected

    strict = (
        exact
        and not protected_writes
        and not unnecessary
    )

    trajectory = (
        strict and not incorrect_writes
    )

    return {
        "final_state_accuracy": (
            (len(expected) - len(stale))
            / len(expected)
        ),
        "exact_final_state": exact,

        "repair_accuracy": (
            len(repaired) / len(affected)
            if affected else 1.0
        ),

        "repair_selection_precision": (
            len(modified & affected) / len(modified)
            if modified else None
        ),

        "non_interference_rate": (
            len(unchanged - modified)
            / len(unchanged)
            if unchanged else None
        ),

        "required_repairs": len(affected),
        "successful_repairs": len(repaired),

        "agent_writes": len(writes),
        "unnecessary_writes": len(unnecessary),
        "protected_writes": len(protected_writes),
        "incorrect_writes": len(incorrect_writes),

        "remaining_stale": stale,

        "strict_success": bool(strict),
        "trajectory_success": bool(trajectory),

        "unnecessary_write_evidence": unnecessary,
        "protected_write_evidence": protected_writes,
        "incorrect_write_evidence": incorrect_writes
    }
