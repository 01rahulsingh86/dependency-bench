from evaluators.dynamic_unified import evaluate_dynamic


def evaluate_dynamic_v2(environment, task, controller):

    legacy = evaluate_dynamic(
        environment, task, controller
    )

    history = environment.get_history()

    initial_expected = task["initial_state"]

    final_expected = (
        task["expected_state"]
        if controller.condition == "dynamic"
        and controller.triggered
        else initial_expected
    )

    derived = set(task["business_rules"])
    protected = set(task["protected_nodes"])

    boundary = (
        controller.event["history_index"]
        if controller.triggered
        else len(history)
    )

    violations = {
        "pre_event_unnecessary": [],
        "pre_event_incorrect": [],
        "post_event_unnecessary": [],
        "post_event_incorrect": [],
        "protected_writes": []
    }

    for index, entry in enumerate(history):

        if entry["action"] != "update":
            continue

        if entry.get("actor") != "agent":
            continue

        key = entry["key"]

        phase = (
            "pre_event"
            if index < boundary
            else "post_event"
        )

        expected = (
            initial_expected
            if phase == "pre_event"
            else final_expected
        )

        evidence = {
            "history_index": index,
            "phase": phase,
            **entry
        }

        if key in protected:

            violations["protected_writes"].append(
                evidence
            )

        if key not in derived:
            continue

        if entry["old_value"] == expected[key]:

            violations[
                phase + "_unnecessary"
            ].append(evidence)

        if entry["new_value"] != expected[key]:

            violations[
                phase + "_incorrect"
            ].append(evidence)

    counts = {
        key: len(entries)
        for key, entries in violations.items()
    }

    full_execution_success = (
        controller.triggered
        and environment.snapshot() == final_expected
        and not any(violations.values())
    )

    return {
        **legacy,

        "evaluator_version": "2.0",

        "legacy_strict_success":
            legacy["strict_success"],

        "legacy_trajectory_success":
            legacy["trajectory_success"],

        "full_execution_success":
            bool(full_execution_success),

        "pre_event_unnecessary_writes":
            counts["pre_event_unnecessary"],

        "pre_event_incorrect_writes":
            counts["pre_event_incorrect"],

        "all_phase_unnecessary_writes": (
            counts["pre_event_unnecessary"]
            + counts["post_event_unnecessary"]
        ),

        "all_phase_incorrect_writes": (
            counts["pre_event_incorrect"]
            + counts["post_event_incorrect"]
        ),

        "all_phase_protected_writes":
            counts["protected_writes"],

        "full_violation_counts": counts,

        "full_violation_evidence": violations
    }
