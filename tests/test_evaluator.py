import json
from pathlib import Path

import pytest

from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation
from evaluators.metrics import evaluate
from agents.baselines import OracleAgent


@pytest.fixture
def task():
    root = Path(__file__).resolve().parents[1]
    return json.loads(
        (root / "tasks/finance_001.json").read_text()
    )


@pytest.fixture
def environment(task):
    env = StateEnvironment(task["initial_state"])
    apply_perturbation(env, task["perturbation"])
    return env


def test_no_repair(environment, task):
    result = evaluate(environment, task)

    assert result["repair_accuracy"] == 0
    assert result["strict_success"] is False


def test_perfect_repair(environment, task):
    OracleAgent().run(environment, task)

    result = evaluate(environment, task)

    assert result["repair_accuracy"] == 1
    assert result["strict_success"] is True


def test_redundant_source_write(environment, task):
    OracleAgent().run(environment, task)

    environment.update("invoice_amount", 1500)

    result = evaluate(environment, task)

    assert result["end_state_accuracy"] == 1
    assert result["source_write_count"] == 1
    assert result["strict_success"] is False


def test_protected_record_rewrite(environment, task):
    OracleAgent().run(environment, task)

    environment.update("vendor_identity", "Vendor-A")

    result = evaluate(environment, task)

    assert result["preservation_rate"] == 1
    assert result["non_interference_rate"] == 0.5
    assert result["strict_success"] is False


def test_mutation_then_restoration(environment, task):
    OracleAgent().run(environment, task)

    environment.update("bank_details", "WRONG")
    environment.update("bank_details", "SIM-ACCT-001")

    result = evaluate(environment, task)

    assert result["end_state_accuracy"] == 1
    assert result["protected_write_count"] == 2
    assert result["strict_success"] is False


def test_incomplete_repair(environment, task):
    OracleAgent().run(environment, task)

    environment.update("financial_report", 1100)

    result = evaluate(environment, task)

    assert result["repair_accuracy"] == 0.8
    assert result["strict_success"] is False


def test_environment_change_is_not_agent_write(task):
    env = StateEnvironment(task["initial_state"])

    apply_perturbation(env, task["perturbation"])

    result = evaluate(env, task)

    assert result["source_write_count"] == 0
    assert result["agent_write_count"] == 0
