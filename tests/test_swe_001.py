import json
from pathlib import Path

import pytest

from agents.symbolic_agent import SymbolicAgent
from environments.state import StateEnvironment
from environments.perturbations import apply_perturbation


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def task():

    return json.loads(
        (
            ROOT
            / "tasks/v1/software/swe_001.json"
        ).read_text()
    )


def test_initial_consistency(task):

    agent = SymbolicAgent()

    computed = agent.solve(
        task["initial_state"],
        task["business_rules"]
    )

    assert computed == task["initial_state"]


def test_expected_state(task):

    env = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        env, task["perturbation"]
    )

    computed = SymbolicAgent().solve(
        env.snapshot(),
        task["business_rules"]
    )

    assert computed == task["expected_state"]


def test_selective_repair(task):

    env = StateEnvironment(
        task["initial_state"]
    )

    apply_perturbation(
        env, task["perturbation"]
    )

    public = {
        "business_rules": task["business_rules"]
    }

    result = SymbolicAgent().run(
        env, public
    )

    assert env.snapshot() == task["expected_state"]

    assert result["write_count"] == 5

    assert set(result["writes"]) == set(
        task["affected_nodes"]
    )

    assert not (
        set(result["writes"])
        & set(task["unchanged_nodes"])
    )


def test_circular_dependency():

    with pytest.raises(ValueError):

        SymbolicAgent().build_graph({
            "a": "{b}",
            "b": "{a}"
        })
