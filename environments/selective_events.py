from environments.dynamic_events import (
    DynamicEventController
)


class SelectiveEventController(
    DynamicEventController
):

    def __init__(self, task, condition):

        super().__init__(
            expected_before=task["expected_before"],
            affected_nodes=task["derived_nodes"],
            condition=condition,
            trigger_after=len(task["derived_nodes"])
        )

        self.history_index = None

    def after_tool(
        self,
        environment,
        name,
        arguments,
        result,
        round_number
    ):

        event = super().after_tool(
            environment,
            name,
            arguments,
            result,
            round_number
        )

        if event is not None:

            self.history_index = len(
                environment.get_history()
            )

            self.event["history_index"] = (
                self.history_index
            )

        return event
