from environments.perturbations import apply_perturbation


class DynamicEventController:

    def __init__(
        self,
        expected_before,
        affected_nodes,
        condition="dynamic",
        trigger_after=2
    ):
        if condition not in {"control", "dynamic"}:
            raise ValueError("Invalid condition")

        self.expected_before = expected_before
        self.affected_nodes = set(affected_nodes)
        self.condition = condition
        self.trigger_after = trigger_after

        self.completed_nodes = set()
        self.triggered = False
        self.trigger_round = None
        self.event = None

    def after_tool(
        self,
        environment,
        name,
        arguments,
        result,
        round_number
    ):
        if self.triggered:
            return None

        if name != "update_record":
            return None

        if result.get("status") != "updated":
            return None

        key = arguments.get("key")

        if key not in self.affected_nodes:
            return None

        if result["new_value"] != self.expected_before[key]:
            return None

        self.completed_nodes.add(key)

        current = environment.snapshot()

        correct_nodes = {
            node for node in self.completed_nodes
            if current[node] == self.expected_before[node]
        }

        if len(correct_nodes) < self.trigger_after:
            return None

        self.triggered = True
        self.trigger_round = round_number

        if self.condition == "dynamic":

            self.event = apply_perturbation(
                environment,
                {
                    "key": "invoice_amount",
                    "new_value": 1500
                }
            )

            return {
                "event_type": "source_update",
                "record": "invoice_amount",
                "current_value": 1500,
                "message": (
                    "An external update has changed "
                    "the invoice amount to 1500."
                )
            }

        self.event = {
            "condition": "control",
            "source_changed": False
        }

        return {
            "event_type": "source_status",
            "record": "invoice_amount",
            "current_value": 1000,
            "message": (
                "An external status check confirms "
                "the invoice amount remains 1000."
            )
        }
