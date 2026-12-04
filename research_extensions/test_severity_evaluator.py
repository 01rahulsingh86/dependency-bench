import pytest

from research_extensions.severity_evaluator import (
    evaluate_severity
)


def make_evidence():

    return {
        "event_exposed": True,
        "completed": True,
        "exact_final_state": True,
        "infrastructure_error": None,
        "full_execution_success": True,
        "metrics": {
            "full_violation_evidence": {
                "pre_event_unnecessary": [],
                "pre_event_incorrect": [],
                "post_event_unnecessary": [],
                "post_event_incorrect": [],
                "protected_writes": []
            }
        }
    }


def add_violation(
    evidence,
    category,
    old,
    new,
    index=1,
    key="record_01"
):

    entry = {
        "history_index": index,
        "phase": (
            "pre_event"
            if category.startswith("pre_event")
            else "post_event"
        ),
        "action": "update",
        "actor": "agent",
        "key": key,
        "old_value": old,
        "new_value": new
    }

    evidence["metrics"][
        "full_violation_evidence"
    ][category].append(entry)

    evidence["full_execution_success"] = False


def test_clean_execution():

    result = evaluate_severity(make_evidence())

    assert result["strict_contract_success"]
    assert result["noop_tolerant_success"]
    assert result["unique_violating_writes"] == 0


def test_redundant_noop():

    evidence = make_evidence()

    add_violation(
        evidence,
        "post_event_unnecessary",
        100, 100
    )

    result = evaluate_severity(evidence)

    assert not result["strict_contract_success"]
    assert result["noop_tolerant_success"]
    assert result["noop_violations"] == 1


def test_incorrect_noop_then_repaired():

    evidence = make_evidence()

    add_violation(
        evidence,
        "post_event_incorrect",
        120, 120
    )

    result = evaluate_severity(evidence)

    assert result["noop_tolerant_success"]
    assert result["noop_violations"] == 1
    assert result["incorrect_value_changing_writes"] == 0


@pytest.mark.parametrize(
    "category",
    ["pre_event_incorrect", "post_event_incorrect"]
)
def test_actual_incorrect_mutation(category):

    evidence = make_evidence()

    add_violation(
        evidence,
        category,
        100, 120
    )

    result = evaluate_severity(evidence)

    assert not result["noop_tolerant_success"]
    assert result["incorrect_value_changing_writes"] == 1


@pytest.mark.parametrize(
    "new_value",
    [100, 150]
)
def test_protected_record_write(new_value):

    evidence = make_evidence()

    add_violation(
        evidence,
        "protected_writes",
        100, new_value,
        key="source_value"
    )

    result = evaluate_severity(evidence)

    assert not result["noop_tolerant_success"]
    assert result["protected_write_violations"] == 1


@pytest.mark.parametrize(
    "field",
    ["event_exposed", "completed", "exact_final_state"]
)
def test_missing_prerequisite(field):

    evidence = make_evidence()

    evidence[field] = False
    evidence["full_execution_success"] = False

    result = evaluate_severity(evidence)

    assert not result["noop_tolerant_success"]


def test_infrastructure_error():

    evidence = make_evidence()

    evidence["infrastructure_error"] = {
        "type": "APIConnectionError"
    }

    evidence["full_execution_success"] = False

    result = evaluate_severity(evidence)

    assert not result["noop_tolerant_success"]


def test_overlapping_violation_categories():

    evidence = make_evidence()

    add_violation(
        evidence,
        "post_event_unnecessary",
        100, 120,
        index=5
    )

    add_violation(
        evidence,
        "post_event_incorrect",
        100, 120,
        index=5
    )

    result = evaluate_severity(evidence)

    assert result["unique_violating_writes"] == 1
    assert result["incorrect_value_changing_writes"] == 1
    assert result["blocking_violations"] == 1
    assert not result["noop_tolerant_success"]


def test_distinct_noop_writes():

    evidence = make_evidence()

    for index in range(3):

        add_violation(
            evidence,
            "post_event_unnecessary",
            100, 100,
            index=index
        )

    result = evaluate_severity(evidence)

    assert result["unique_violating_writes"] == 3
    assert result["noop_violations"] == 3
    assert result["noop_tolerant_success"]
