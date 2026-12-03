import pytest

from agents.symbolic_agent import SymbolicAgent
from benchmark.density_tasks import (
    generate_density_task,
    DENSITIES
)


@pytest.mark.parametrize("density", DENSITIES)
def test_density_ground_truth(density):

    task = generate_density_task(density)

    assert len(task["business_rules"]) == 20

    assert len(task["affected_nodes"]) == (
        density * 20 // 100
    )

    assert len(task["unchanged_nodes"]) == (
        20 - density * 20 // 100
    )

    agent = SymbolicAgent()

    before = agent.solve(
        task["initial_state"],
        task["business_rules"]
    )

    assert before == task["initial_state"]

    state = task["initial_state"].copy()
    state["source_value"] = 150

    after = agent.solve(
        state,
        task["business_rules"]
    )

    assert after == task["expected_state"]


def test_constant_topology():

    agent = SymbolicAgent()

    graphs = []

    for density in DENSITIES:

        task = generate_density_task(density)

        graph = agent.build_graph(
            task["business_rules"]
        )

        graphs.append(set(graph.edges()))

    assert all(
        graph == graphs[0]
        for graph in graphs
    )


def test_seed_reproducibility():

    assert (
        generate_density_task(50, seed=42)
        == generate_density_task(50, seed=42)
    )


def test_seed_variation():

    a = generate_density_task(50, seed=42)
    b = generate_density_task(50, seed=99)

    assert (
        a["affected_nodes"]
        != b["affected_nodes"]
    )


def test_nested_density_conditions():

    previous = set()

    for density in DENSITIES:

        task = generate_density_task(density)

        current = set(task["affected_nodes"])

        assert previous <= current

        previous = current
