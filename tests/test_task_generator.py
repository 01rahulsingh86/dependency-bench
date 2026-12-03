import networkx as nx
import pytest

from benchmark.task_generator import generate_task


@pytest.mark.parametrize("depth", [1, 3, 6, 12])
def test_graph_structure(depth):

    task = generate_task(depth)

    graph = nx.DiGraph()

    for edge in task["dependency_edges"]:
        graph.add_edge(
            edge["source"],
            edge["target"]
        )

    assert nx.is_directed_acyclic_graph(graph)
    assert nx.dag_longest_path_length(graph) == depth

    assert len(graph.nodes) == 13
    assert len(graph.edges) == 12

    descendants = nx.descendants(
        graph, "invoice_amount"
    )

    assert descendants == set(
        task["affected_nodes"]
    )


@pytest.mark.parametrize("depth", [1, 3, 6, 12])
def test_ground_truth(depth):

    task = generate_task(depth)

    before = task["expected_before"]
    after = task["expected_state"]

    assert before["invoice_amount"] == 1000
    assert after["invoice_amount"] == 1500

    for edge in task["dependency_edges"]:

        parent = edge["source"]
        child = edge["target"]
        offset = edge["offset"]

        assert before[child] == before[parent] + offset
        assert after[child] == after[parent] + offset

        assert after[child] - before[child] == 500

    for key in task["protected_nodes"]:
        assert before[key] == after[key]


def test_reproducibility():

    assert generate_task(6, seed=42) == \
        generate_task(6, seed=42)


def test_seed_variation():

    assert generate_task(6, seed=42) != \
        generate_task(6, seed=43)


def test_invalid_depth():

    with pytest.raises(ValueError):
        generate_task(5)
