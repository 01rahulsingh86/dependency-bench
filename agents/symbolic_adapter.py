from agents.symbolic_agent import SymbolicAgent
from agents.general_tools import execute_tool


class SymbolicAdapter:

    name = "symbolic"

    def run(self, environment, public_task):

        trace = []

        def call(name, arguments):

            result = execute_tool(
                environment,
                name,
                arguments
            )

            trace.append({
                "tool": name,
                "arguments": arguments,
                "result": result
            })

            if "error" in result:
                raise RuntimeError(result["error"])

            return result

        records = call(
            "list_records", {}
        )["records"]

        current = {}

        for key in records:

            current[key] = call(
                "read_record",
                {"key": key}
            )["value"]

        solver = SymbolicAgent()

        rules = public_task["business_rules"]

        computed = solver.solve(
            current, rules
        )

        graph = solver.build_graph(rules)

        import networkx as nx

        for key in nx.topological_sort(graph):

            if key not in rules:
                continue

            if current[key] != computed[key]:

                call(
                    "update_record",
                    {
                        "key": key,
                        "value": computed[key]
                    }
                )

        return {
            "status": "completed",
            "tool_calls": len(trace),
            "trace": trace,
            "final_response": None
        }
