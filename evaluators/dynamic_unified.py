def evaluate_dynamic(
    environment,
    task,
    controller
):

    final = environment.snapshot()
    history = environment.get_history()

    before = task["initial_state"]

    expected = (
        task["expected_state"]
        if controller.condition == "dynamic"
        and controller.triggered
        else before
    )

    protected = set(task["protected_nodes"])
    derived = set(task["business_rules"])

    writes = [
        entry for entry in history
        if entry["action"] == "update"
        and entry.get("actor") == "agent"
    ]

    protected_writes = [
        entry for entry in writes
        if entry["key"] in protected
    ]

    stale = sorted(
        key for key in expected
        if final[key] != expected[key]
    )

    invalidated = set()
    preserved = set()
    post_writes = []

    if controller.triggered:

        event = controller.event

        snapshot = event["before"]

        invalidated = {
            key for key in derived
            if snapshot[key] == before[key]
            and snapshot[key] != expected[key]
        }

        preserved = {
            key for key in derived
            if snapshot[key] == expected[key]
        }

        post_writes = [
            entry
            for entry in history[
                event["history_index"]:
            ]
            if entry["action"] == "update"
            and entry.get("actor") == "agent"
        ]

    unnecessary = [
        entry for entry in post_writes
        if entry["key"] in derived
        and entry["old_value"]
        == expected[entry["key"]]
    ]

    incorrect = [
        entry for entry in post_writes
        if entry["key"] in derived
        and entry["new_value"]
        != expected[entry["key"]]
    ]

    touched = {
        entry["key"] for entry in post_writes
    }

    recovered = {
        key for key in invalidated
        if final[key] == expected[key]
    }

    strict = (
        controller.triggered
        and final == expected
        and not protected_writes
        and not unnecessary
    )

    return {
        "event_exposed": controller.triggered,

        "final_state_accuracy": (
            (len(expected) - len(stale))
            / len(expected)
        ),

        "exact_final_state": final == expected,

        "invalidated_records": sorted(
            invalidated
        ),

        "recovered_records": sorted(recovered),

        "recovery_rate": (
            len(recovered) / len(invalidated)
            if invalidated else None
        ),

        "preserved_records": sorted(preserved),

        "selective_non_interference": (
            len(preserved - touched)
            / len(preserved)
            if preserved else None
        ),

        "post_event_writes": len(post_writes),

        "unnecessary_writes": len(unnecessary),

        "incorrect_writes": len(incorrect),

        "protected_writes": len(protected_writes),

        "remaining_stale": stale,

        "strict_success": bool(strict),

        "trajectory_success": bool(
            strict and not incorrect
        ),

        "unnecessary_write_evidence":
            unnecessary,

        "incorrect_write_evidence":
            incorrect
    }
