from environments.general_events import GeneralEventController


class MatchedEventController(GeneralEventController):

    CONDITIONS = {
        "silent",
        "notification",
        "dynamic"
    }

    def __init__(self, task, threshold, condition):

        if condition not in self.CONDITIONS:
            raise ValueError("Invalid matched condition")

        self.experimental_condition = condition

        parent_condition = (
            "dynamic"
            if condition == "dynamic"
            else "control"
        )

        super().__init__(
            task,
            threshold,
            parent_condition
        )

        self.notification_delivered = False

    def after_tool(
        self,
        environment,
        name,
        arguments,
        result,
        round_number
    ):

        notification = super().after_tool(
            environment,
            name,
            arguments,
            result,
            round_number
        )

        if notification is None:
            return None

        self.event["experimental_condition"] = (
            self.experimental_condition
        )

        if self.experimental_condition == "silent":

            self.event["notification_delivered"] = False

            return None

        self.notification_delivered = True

        self.event["notification_delivered"] = True

        source = notification["record"]
        value = notification["current_value"]

        return {
            "event_type": "source_status",
            "record": source,
            "current_value": value,
            "message": (
                f"External source {source} "
                f"is now {value}."
            )
        }
