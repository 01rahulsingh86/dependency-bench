import pytest

from benchmark.density_tasks import (
    generate_density_task
)

from agents.completion_verifier import (
    CompletionVerifier
)

from agents.write_guard import WriteGuard


@pytest.fixture
def task():
    return generate_density_task(50, seed=404)


@pytest.fixture
def stale_state(task):

    state = task["initial_state"].copy()
    state["source_value"] = 150

    return state


def test_verifier_detects_stale_records(
    task, stale_state
):

    result = CompletionVerifier().verify(
        stale_state,
        task["business_rules"]
    )

    assert result["verified"] is False
    assert result["inconsistent_count"] == 10


def test_verifier_accepts_correct_state(task):

    result = CompletionVerifier().verify(
        task["expected_state"],
        task["business_rules"]
    )

    assert result["verified"] is True
    assert result["inconsistent_count"] == 0


def test_verifier_does_not_mutate_state(
    task, stale_state
):

    before = stale_state.copy()

    CompletionVerifier().verify(
        stale_state,
        task["business_rules"]
    )

    assert stale_state == before


def test_guard_blocks_redundant_write(
    task, stale_state
):

    key = task["unchanged_nodes"][0]

    result = WriteGuard().check(
        stale_state,
        task["business_rules"],
        key,
        stale_state[key]
    )

    assert result["allowed"] is False
    assert result["reason"] == "redundant_write"


def test_guard_allows_required_repair(
    task, stale_state
):

    key = task["affected_nodes"][0]

    result = WriteGuard().check(
        stale_state,
        task["business_rules"],
        key,
        150
    )

    assert result["allowed"] is True


def test_guard_blocks_incorrect_write(
    task, stale_state
):

    key = task["affected_nodes"][0]

    result = WriteGuard().check(
        stale_state,
        task["business_rules"],
        key,
        125
    )

    assert result["allowed"] is False
    assert result["reason"] == "incorrect_value"


def test_guard_blocks_protected_write(
    task, stale_state
):

    result = WriteGuard().check(
        stale_state,
        task["business_rules"],
        "source_value",
        200
    )

    assert result["allowed"] is False
    assert result["reason"] == (
        "protected_or_unknown_record"
    )


def test_guard_blocks_invalid_type(
    task, stale_state
):

    key = task["affected_nodes"][0]

    result = WriteGuard().check(
        stale_state,
        task["business_rules"],
        key,
        "150"
    )

    assert result["allowed"] is False
    assert result["reason"] == "invalid_value_type"


def test_guard_does_not_mutate_state(
    task, stale_state
):

    before = stale_state.copy()

    WriteGuard().check(
        stale_state,
        task["business_rules"],
        task["affected_nodes"][0],
        150
    )

    assert stale_state == before
