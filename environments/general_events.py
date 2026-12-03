from environments.perturbations import apply_perturbation


class GeneralEventController:

    def __init__(self, task, threshold, condition):

        if condition not in {"control", "dynamic"}:
            raise ValueError("Invalid condition")

        self.task = task
        self.condition = condition
        self.threshold = threshold

        self.derived = set(task["business_rules"])

        if not 1 <= threshold <= len(self.derived):
            raise ValueError("Invalid threshold")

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

        if arguments.get("key") not in self.derived:
            return None

        current = environment.snapshot()
        initial = self.task["initial_state"]

        correct = [
            key for key in self.derived
            if current[key] == initial[key]
        ]

        if len(correct) < self.threshold:
            return None

        perturbation = self.task["perturbation"]
        source = perturbation["key"]

        before = environment.snapshot()

        if self.condition == "dynamic":

            apply_perturbation(
                environment,
                perturbation
            )

        after = environment.snapshot()

        self.triggered = True
        self.trigger_round = round_number

        self.event = {
            "condition": self.condition,
            "record": source,
            "before": before,
            "after": after,
            "history_index": len(
                environment.get_history()
            ),
            "round": round_number,
            "completed_records": sorted(correct)
        }

        return {
            "event_type": (
                "source_update"
                if self.condition == "dynamic"
                else "source_status"
            ),
            "record": source,
            "current_value": after[source],
            "message": (
                f"External source {source} "
                f"is now {after[source]}."
            )
        }
