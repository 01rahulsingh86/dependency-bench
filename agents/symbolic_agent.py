from string import Formatter
import networkx as nx


class SymbolicAgent:

    name = "symbolic"

    def dependencies(self, rule):

        if isinstance(rule, str):

            fields = []

            for _, field, spec, conversion in (
                Formatter().parse(rule)
            ):

                if field is None:
                    continue

                if (
                    not field.isidentifier()
                    or spec
                    or conversion
                ):
                    raise ValueError(
                        f"Unsupported template: {rule}"
                    )

                fields.append(field)

            return fields

        op = rule["op"]

        if op in {"sum", "min"}:
            return rule["sources"]

        if op == "floor_div":
            return [rule["source"]]

        if op == "if_ge":
            return [
                rule["left"],
                rule["right"]
            ]

        if op == "lookup":
            return [rule["source"]]

        if op == "if_equal":
            return [
                rule["left"],
                rule["right"]
            ]

        raise ValueError(
            f"Unsupported operation: {op}"
        )

    def evaluate_rule(self, rule, values):

        if isinstance(rule, str):
            return rule.format_map(values)

        op = rule["op"]

        if op == "sum":
            return sum(
                values[k] for k in rule["sources"]
            )

        if op == "min":
            return min(
                values[k] for k in rule["sources"]
            )

        if op == "floor_div":
            return (
                values[rule["source"]]
                // rule["divisor"]
            )

        if op == "if_ge":
            return (
                rule["then"]
                if values[rule["left"]]
                >= values[rule["right"]]
                else rule["else"]
            )

        if op == "lookup":

            value = values[rule["source"]]

            return rule["cases"][value]

        if op == "if_equal":

            equal = (
                values[rule["left"]]
                == values[rule["right"]]
            )

            return (
                rule["then"]
                if equal
                else rule["else"]
            )

        raise ValueError(
            f"Unsupported operation: {op}"
        )

    def build_graph(self, rules):

        graph = nx.DiGraph()

        for target, rule in rules.items():

            graph.add_node(target)

            for parent in self.dependencies(rule):

                graph.add_edge(parent, target)

        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("Circular dependency")

        return graph

    def solve(self, current, rules):

        graph = self.build_graph(rules)

        computed = current.copy()

        for node in nx.topological_sort(graph):

            if node in rules:

                computed[node] = self.evaluate_rule(
                    rules[node], computed
                )

            elif node not in computed:

                raise ValueError(
                    f"Unknown source: {node}"
                )

        return computed

    def run(self, environment, public_task):

        rules = public_task["business_rules"]

        current = environment.snapshot()
        computed = self.solve(current, rules)

        graph = self.build_graph(rules)
        writes = []

        for key in nx.topological_sort(graph):

            if key not in rules:
                continue

            if current[key] != computed[key]:

                environment.update(
                    key, computed[key]
                )

                writes.append(key)

        return {
            "status": "completed",
            "writes": writes,
            "write_count": len(writes)
        }
