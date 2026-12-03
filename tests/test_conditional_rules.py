import pytest

from agents.symbolic_agent import SymbolicAgent
from benchmark.dataset import load_tasks


def test_lookup():

    result = SymbolicAgent().solve(
        {"version": "3.0.0"},
        {
            "auth": {
                "op": "lookup",
                "source": "version",
                "cases": {
                    "2.9.0": "legacy-token",
                    "3.0.0": "oauth2"
                }
            }
        }
    )

    assert result["auth"] == "oauth2"


def test_deployment_gate():

    task = load_tasks()["SWE-002"]

    state = task["initial_state"].copy()

    state["approved_version"] = "3.0.0"

    result = SymbolicAgent().solve(
        state,
        task["business_rules"]
    )

    assert result["deployment_gate"] == "blocked"

    assert result["tested_version"] == "2.9.0"

    state["tested_version"] = "3.0.0"

    result = SymbolicAgent().solve(
        state,
        task["business_rules"]
    )

    assert result["deployment_gate"] == "eligible"


def test_unknown_operation():

    with pytest.raises(ValueError):

        SymbolicAgent().build_graph({
            "record": {
                "op": "unsupported"
            }
        })
