def evaluate_selective(
    environment,
    task,
    event,
    condition
):

    current = environment.snapshot()
    history = environment.get_history()

    expected = (
        task["expected_state"]
        if condition == "dynamic"
        else task["expected_before"]
    )

    affected = (
        set(task["affected_nodes"])
        if condition == "dynamic"
        else set()
    )

    unchanged = (
        set(task["derived_nodes"]) - affected
    )

    writes = [
        entry for entry in history
        if entry["action"] == "update"
        and entry.get("actor") == "agent"
    ]

    if condition == "dynamic":

        event_indices = [
            i for i, entry in enumerate(history)
            if entry["action"] == "update"
            and entry.get("actor") == "environment"
        ]

        if len(event_indices) != 1:
            raise ValueError(
                "Expected exactly one environment event"
            )

        post_history = history[event_indices[0] + 1:]

    else:
        post_history = history[
            event["history_index"]:
        ]

    post_writes = [
        entry for entry in post_history
        if entry["action"] == "update"
        and entry.get("actor") == "agent"
    ]

    modified = {
        entry["key"] for entry in post_writes
    }

    repaired = {
        key for key in affected
        if current[key] == expected[key]
    }

    unnecessary = [
        entry for entry in post_writes
        if entry["key"] in unchanged
    ]

    protected_writes = [
        entry for entry in writes
        if entry["key"] in task["protected_nodes"]
    ]

    repair_accuracy = (
        len(repaired) / len(affected)
        if affected else None
    )

    precision = (
        len(modified & affected) / len(modified)
        if modified else None
    )

    non_interference = (
        len(unchanged - modified) / len(unchanged)
        if unchanged else None
    )

    final_accuracy = sum(
        current[key] == expected[key]
        for key in expected
    ) / len(expected)

    return {
        "repair_accuracy": repair_accuracy,
        "repair_selection_precision": precision,
        "selective_non_interference": non_interference,
        "end_state_accuracy": final_accuracy,
        "required_repairs": len(affected),
        "successful_repairs": len(repaired),
        "post_event_writes": len(post_writes),
        "unnecessary_post_event_writes": len(unnecessary),
        "protected_writes": len(protected_writes),
        "incorrect_post_event_writes": sum(
            entry["new_value"] != expected[entry["key"]]
            for entry in post_writes
        ),
        "remaining_stale": sorted(
            affected - repaired
        ),
        "strict_success": (
            current == expected
            and not unnecessary
            and not protected_writes
        )
    }
