from environments.state import StateEnvironment
from environments.dynamic_events import DynamicEventController


def test_dynamic_trigger():

    env = StateEnvironment({
        "invoice_amount": 1000,
        "tax_calculation": 0,
        "payment_amount": 0
    })

    controller = DynamicEventController(
        expected_before={
            "tax_calculation": 100,
            "payment_amount": 1000
        },
        affected_nodes=[
            "tax_calculation",
            "payment_amount"
        ]
    )

    def write(key, value, round_number):
        result = env.update(key, value)

        return controller.after_tool(
            env,
            "update_record",
            {"key": key, "value": value},
            result,
            round_number
        )

    assert write("tax_calculation", 100, 1) is None

    assert env.snapshot()["invoice_amount"] == 1000

    # Duplicate write must not trigger the event.
    assert write("tax_calculation", 100, 2) is None

    event = write("payment_amount", 1000, 3)

    assert event["event_type"] == "source_update"
    assert controller.triggered is True
    assert controller.trigger_round == 3

    assert env.snapshot()["invoice_amount"] == 1500

    # The event must never trigger twice.
    assert write("payment_amount", 1500, 4) is None


def test_control_condition():

    env = StateEnvironment({
        "invoice_amount": 1000,
        "tax_calculation": 0
    })

    controller = DynamicEventController(
        expected_before={"tax_calculation": 100},
        affected_nodes=["tax_calculation"],
        condition="control",
        trigger_after=1
    )

    result = env.update("tax_calculation", 100)

    event = controller.after_tool(
        env,
        "update_record",
        {"key": "tax_calculation", "value": 100},
        result,
        1
    )

    assert controller.triggered is True
    assert event["event_type"] == "source_status"
    assert env.snapshot()["invoice_amount"] == 1000
