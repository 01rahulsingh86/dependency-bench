def calculate(invoice, service):

    values = {
        "invoice_amount": invoice,
        "service_fee": service,
        "vendor_identity": "Vendor-A",
        "bank_details": "SIM-ACCT-001"
    }

    values["tax"] = invoice // 10

    values["capped_fee"] = min(
        invoice // 10, 80
    )

    values["gross_tax"] = values["tax"] * 2

    values["reserve"] = (
        values["capped_fee"] + 10
    )

    values["risk_provision"] = (
        values["gross_tax"] + values["reserve"]
    )

    values["invoice_total"] = (
        invoice + values["tax"]
        + values["capped_fee"]
    )

    values["service_tax"] = service // 10
    values["service_total"] = service + 50

    values["fee_report"] = (
        values["service_tax"] * 2
    )

    values["fee_ledger"] = (
        values["service_total"] + 50
    )

    values["service_report"] = (
        values["fee_report"]
        + values["fee_ledger"]
    )

    values["combined_total"] = (
        values["invoice_total"]
        + values["service_report"]
    )

    return values


def generate_selective_task():

    before = calculate(1000, 200)
    after = calculate(1500, 200)

    sources = [
        "invoice_amount",
        "service_fee",
        "vendor_identity",
        "bank_details"
    ]

    derived = [
        key for key in before
        if key not in sources
    ]

    changed = [
        key for key in derived
        if before[key] != after[key]
    ]

    unchanged = [
        key for key in derived
        if before[key] == after[key]
    ]

    initial = before.copy()

    for key in derived:
        initial[key] = 0

    return {
        "task_id": "FIN-SELECTIVE-001",
        "initial_state": initial,
        "expected_before": before,
        "expected_state": after,
        "derived_nodes": derived,
        "affected_nodes": changed,
        "unchanged_nodes": unchanged,
        "protected_nodes": sources,
        "perturbation": {
            "key": "invoice_amount",
            "new_value": 1500
        },
        "business_rules": [
            "tax equals invoice_amount divided "
            "by 10, rounded down.",

            "capped_fee equals the smaller of "
            "invoice_amount divided by 10 "
            "(rounded down) and 80.",

            "gross_tax equals tax multiplied by 2.",

            "reserve equals capped_fee plus 10.",

            "risk_provision equals gross_tax "
            "plus reserve.",

            "invoice_total equals invoice_amount "
            "plus tax plus capped_fee.",

            "service_tax equals service_fee "
            "divided by 10, rounded down.",

            "service_total equals service_fee "
            "plus 50.",

            "fee_report equals service_tax "
            "multiplied by 2.",

            "fee_ledger equals service_total "
            "plus 50.",

            "service_report equals fee_report "
            "plus fee_ledger.",

            "combined_total equals invoice_total "
            "plus service_report."
        ]
    }
