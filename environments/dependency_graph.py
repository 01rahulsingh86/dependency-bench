import networkx as nx


class DependencyGraph:

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_node(self, name):
        self.graph.add_node(name)

    def add_dependency(self, source, target):
        self.graph.add_edge(source, target)

    def validate(self):
        if not nx.is_directed_acyclic_graph(self.graph):
            raise ValueError("Circular dependency detected")

    def get_affected_nodes(self, changed_nodes):
        self.validate()
        affected = set()

        for node in changed_nodes:
            if node not in self.graph:
                raise ValueError(f"Unknown node: {node}")

            affected.update(nx.descendants(self.graph, node))

        return affected - set(changed_nodes)

    def get_unaffected_nodes(self, changed_nodes):
        affected = self.get_affected_nodes(changed_nodes)

        return (
            set(self.graph.nodes)
            - affected
            - set(changed_nodes)
        )

    def get_repair_order(self, changed_nodes):
        affected = self.get_affected_nodes(changed_nodes)

        return [
            node
            for node in nx.topological_sort(self.graph)
            if node in affected
        ]
