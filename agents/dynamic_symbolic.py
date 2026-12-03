import networkx as nx

from agents.symbolic_agent import SymbolicAgent
from agents.general_tools import execute_tool


class DynamicSymbolicAgent:

    name = "dynamic_symbolic"

    def run(
        self,
        environment,
        public_task,
        event_controller=None
    ):

        trace = []

        def call(name, arguments):

            result = execute_tool(
                environment,
                name,
                arguments
            )

            if "error" in result:
                raise RuntimeError(result["error"])

            event = None

            if event_controller:

                event = event_controller.after_tool(
                    environment,
                    name,
                    arguments,
                    result,
                    len(trace) + 1
                )

            trace.append({
                "tool": name,
                "arguments": arguments,
                "result": result,
                "environment_event": event
            })

            return result, event

        solver = SymbolicAgent()
        rules = public_task["business_rules"]

        graph = solver.build_graph(rules)

        for attempt in range(10):

            result, _ = call(
                "list_records", {}
            )

            current = {}

            for key in result["records"]:

                value, _ = call(
                    "read_record",
                    {"key": key}
                )

                current[key] = value["value"]

            computed = solver.solve(
                current, rules
            )

            interrupted = False

            for key in nx.topological_sort(graph):

                if key not in rules:
                    continue

                if current[key] == computed[key]:
                    continue

                _, event = call(
                    "update_record",
                    {
                        "key": key,
                        "value": computed[key]
                    }
                )

                if event is not None:

                    interrupted = True
                    break

            if not interrupted:

                return {
                    "status": "completed",
                    "tool_calls": len(trace),
                    "trace": trace
                }

        return {
            "status": "max_attempts_exceeded",
            "tool_calls": len(trace),
            "trace": trace
        }
