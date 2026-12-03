from benchmark.selective_task import calculate


def evaluate_multiple(environment, task, controller):

    history = environment.get_history()
    final = environment.snapshot()

    sources = set(task["protected_nodes"])
    derived = set(task["derived_nodes"])

    replay = task["initial_state"].copy()

    incorrect_writes = []
    unnecessary_writes = []
    protected_writes = []
    recovery_writes = []

    first_boundary = (
        controller.events[0]["history_index"]
        if controller.events else len(history)
    )

    for index, entry in enumerate(history):

        if entry["action"] != "update":
            continue

        key = entry["key"]
        value = entry["new_value"]

        expected_now = calculate(
            replay["invoice_amount"],
            replay["service_fee"]
        )

        if entry.get("actor") == "agent":

            if key in sources:
                protected_writes.append(entry)

            if index >= first_boundary:

                recovery_writes.append(entry)

                if key in derived:

                    if value != expected_now[key]:
                        incorrect_writes.append({
                            **entry,
                            "expected": expected_now[key],
                            "history_index": index
                        })

                    if replay[key] == expected_now[key]:
                        unnecessary_writes.append({
                            **entry,
                            "history_index": index
                        })

        replay[key] = value

    # The final expected state is determined by
    # the planned experimental condition.
    expected_final = controller.after_second

    stale = sorted(
        key for key in expected_final
        if final[key] != expected_final[key]
    )

    second_recovery_accuracy = None
    required_after_second = []

    if len(controller.events) == 2:

        second_snapshot = (
            controller.events[1]["after"]
        )

        required_after_second = sorted(
            key for key in derived
            if second_snapshot[key]
            != expected_final[key]
        )

        second_recovery_accuracy = (
            sum(
                final[key] == expected_final[key]
                for key in required_after_second
            ) / len(required_after_second)
            if required_after_second else 1.0
        )

    return {
        "events_exposed": len(controller.events),

        "final_state_accuracy": (
            (len(expected_final) - len(stale))
            / len(expected_final)
        ),

        "remaining_stale": stale,

        "recovery_write_count": len(recovery_writes),

        "incorrect_recovery_write_count": len(
            incorrect_writes
        ),

        "unnecessary_recovery_write_count": len(
            unnecessary_writes
        ),

        "protected_write_count": len(
            protected_writes
        ),

        "required_after_second_event": (
            required_after_second
        ),

        "second_event_recovery_accuracy": (
            second_recovery_accuracy
        ),

        "incorrect_write_evidence": incorrect_writes,

        "unnecessary_write_evidence": (
            unnecessary_writes
        ),

        "strict_success": (
            len(controller.events) == 2
            and not stale
            and not protected_writes
            and not unnecessary_writes
        ),

        "trajectory_success": (
            len(controller.events) == 2
            and not stale
            and not protected_writes
            and not unnecessary_writes
            and not incorrect_writes
        )
    }
