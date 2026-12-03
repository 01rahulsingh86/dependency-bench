def evaluate(environment, task):

    current = environment.snapshot()
    expected = task["expected_state"]
    affected = set(task["affected_nodes"])
    protected = set(task["protected_nodes"])
    history = environment.get_history()

    agent_updates = [
        event for event in history
        if event["action"] == "update"
        and event.get("actor") == "agent"
    ]

    attempted_repairs = {
        event["key"] for event in agent_updates
    }

    correctly_repaired = {
        key for key in affected
        if current[key] == expected[key]
    }

    protected_writes = [
        event for event in agent_updates
        if event["key"] in protected
    ]

    preserved = {
        key for key in protected
        if current[key] == expected[key]
    }

    untouched = protected - attempted_repairs

    correct_fields = {
        key for key in expected
        if current[key] == expected[key]
    }

    unnecessary_writes = [
        event for event in agent_updates
        if event["old_value"] == event["new_value"]
    ]

    repair_accuracy = (
        len(correctly_repaired) / len(affected)
        if affected else 1.0
    )

    preservation_rate = (
        len(preserved) / len(protected)
        if protected else 1.0
    )

    non_interference_rate = (
        len(untouched) / len(protected)
        if protected else 1.0
    )

    end_state_accuracy = (
        len(correct_fields) / len(expected)
    )

    source_writes = [
        event for event in agent_updates
        if event["key"] == task["perturbation"]["key"]
    ]

    strict_success = (
        current == expected
        and not protected_writes
        and not source_writes
    )

    return {
        "repair_accuracy": repair_accuracy,
        "preservation_rate": preservation_rate,
        "non_interference_rate": non_interference_rate,
        "end_state_accuracy": end_state_accuracy,
        "strict_success": strict_success,
        "agent_write_count": len(agent_updates),
        "protected_write_count": len(protected_writes),
        "source_write_count": len(source_writes),
        "unnecessary_write_count": len(unnecessary_writes),
        "correctly_repaired": sorted(correctly_repaired),
        "remaining_stale": sorted(
            affected - correctly_repaired
        )
    }
