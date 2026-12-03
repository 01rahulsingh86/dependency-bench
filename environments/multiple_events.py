from benchmark.selective_task import calculate
from environments.perturbations import apply_perturbation


class MultipleEventController:

    def __init__(self, task, condition):

        if condition not in {"single", "interacting"}:
            raise ValueError("Invalid condition")

        self.task = task
        self.condition = condition
        self.phase = 0
        self.events = []
        self.first_repair_round = None

        self.derived = set(task["derived_nodes"])

        self.before = calculate(1000, 200)
        self.after_first = calculate(1500, 200)

        self.after_second = calculate(
            1500,
            300 if condition == "interacting" else 200
        )

    def emit_event(
        self,
        environment,
        key,
        value,
        round_number
    ):

        before = environment.snapshot()

        changed = before[key] != value

        if changed:
            apply_perturbation(
                environment,
                {
                    "key": key,
                    "new_value": value
                }
            )

        event = {
            "event_number": len(self.events) + 1,
            "event_type": (
                "source_update"
                if changed else "source_status"
            ),
            "record": key,
            "current_value": value,
            "source_changed": changed,
            "round": round_number,
            "history_index": len(
                environment.get_history()
            ),
            "before": before,
            "after": environment.snapshot()
        }

        self.events.append(event)

        # Only public information goes to the LLM.
        return {
            "event_number": event["event_number"],
            "event_type": event["event_type"],
            "record": key,
            "current_value": value,
            "message": (
                f"External source {key} "
                f"is now {value}."
            )
        }

    def after_tool(
        self,
        environment,
        name,
        arguments,
        result,
        round_number
    ):

        if name != "update_record":
            return None

        if result.get("status") != "updated":
            return None

        key = arguments.get("key")

        if key not in self.derived:
            return None

        current = environment.snapshot()

        if self.phase == 0:

            ready = all(
                current[k] == self.before[k]
                for k in self.derived
            )

            if ready:

                self.phase = 1

                return self.emit_event(
                    environment,
                    "invoice_amount",
                    1500,
                    round_number
                )

        elif self.phase == 1:

            required = (
                self.before[key]
                != self.after_first[key]
            )

            repaired = (
                result["old_value"]
                != self.after_first[key]
                and result["new_value"]
                == self.after_first[key]
            )

            if required and repaired:

                self.first_repair_round = round_number
                self.phase = 2

                service = (
                    300
                    if self.condition == "interacting"
                    else 200
                )

                return self.emit_event(
                    environment,
                    "service_fee",
                    service,
                    round_number
                )

        return None
