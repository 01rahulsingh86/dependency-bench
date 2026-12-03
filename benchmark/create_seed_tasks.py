import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "tasks" / "v1"


def save_task(
    folder, task_id, domain, description,
    initial, rules, protected,
    source, new_value, repairs
):

    expected = {
        **initial,
        source: new_value,
        **repairs
    }

    unchanged = [
        key for key in rules
        if key not in repairs
    ]

    task = {
        "schema_version": "1.0",
        "task_id": task_id,
        "domain": domain,
        "description": description,
        "difficulty": "introductory",
        "initial_state": initial,
        "business_rules": rules,
        "protected_nodes": protected,
        "perturbation": {
            "key": source,
            "new_value": new_value
        },
        "affected_nodes": list(repairs),
        "unchanged_nodes": unchanged,
        "expected_state": expected
    }

    directory = DATASET / folder
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / (
        task_id.lower().replace("-", "_") + ".json"
    )

    if path.exists():
        existing = json.loads(path.read_text())

        if existing == task:
            print(f"Already exists: {task_id}")
            return

        raise FileExistsError(
            f"Existing task differs: {path}"
        )

    path.write_text(json.dumps(task, indent=2))

    print(f"Created: {task_id}")


def main():

    # FINANCE: payment reconciliation

    save_task(
        folder="finance",
        task_id="FIN-002",
        domain="financial_operations",
        description=(
            "Reconcile payment documentation after "
            "the bank issues a revised transaction reference."
        ),
        initial={
            "vendor": "Acme",
            "invoice_id": "INV-104",
            "payment_reference": "TX-800",
            "currency": "USD",
            "payment_receipt": "Acme/TX-800",
            "ledger_entry": "INV-104:Acme/TX-800",
            "reconciliation_report": (
                "Reconciled INV-104:Acme/TX-800"
            ),
            "audit_index": "Audit/TX-800",
            "vendor_profile": "Vendor:Acme",
            "currency_policy": "Settlement:USD"
        },
        rules={
            "payment_receipt":
                "{vendor}/{payment_reference}",
            "ledger_entry":
                "{invoice_id}:{payment_receipt}",
            "reconciliation_report":
                "Reconciled {ledger_entry}",
            "audit_index":
                "Audit/{payment_reference}",
            "vendor_profile":
                "Vendor:{vendor}",
            "currency_policy":
                "Settlement:{currency}"
        },
        protected=[
            "vendor", "invoice_id",
            "payment_reference", "currency"
        ],
        source="payment_reference",
        new_value="TX-921",
        repairs={
            "payment_receipt": "Acme/TX-921",
            "ledger_entry": "INV-104:Acme/TX-921",
            "reconciliation_report": (
                "Reconciled INV-104:Acme/TX-921"
            ),
            "audit_index": "Audit/TX-921"
        }
    )

    # ENTERPRISE: warehouse reassignment

    save_task(
        folder="enterprise",
        task_id="ENT-001",
        domain="enterprise_operations",
        description=(
            "Update fulfillment records after an order "
            "is reassigned to a different warehouse."
        ),
        initial={
            "order_id": "ORD-782",
            "warehouse": "Seattle",
            "customer": "Northstar",
            "sku": "SKU-22",
            "pick_ticket": "Seattle/ORD-782",
            "dispatch_route": "Route:Seattle",
            "shipping_manifest": (
                "Seattle/ORD-782|Route:Seattle"
            ),
            "fulfillment_report": (
                "Northstar:Seattle/ORD-782|Route:Seattle"
            ),
            "customer_record": "Customer:Northstar",
            "product_label": "Product:SKU-22"
        },
        rules={
            "pick_ticket":
                "{warehouse}/{order_id}",
            "dispatch_route":
                "Route:{warehouse}",
            "shipping_manifest":
                "{pick_ticket}|{dispatch_route}",
            "fulfillment_report":
                "{customer}:{shipping_manifest}",
            "customer_record":
                "Customer:{customer}",
            "product_label":
                "Product:{sku}"
        },
        protected=[
            "order_id", "warehouse",
            "customer", "sku"
        ],
        source="warehouse",
        new_value="Portland",
        repairs={
            "pick_ticket": "Portland/ORD-782",
            "dispatch_route": "Route:Portland",
            "shipping_manifest": (
                "Portland/ORD-782|Route:Portland"
            ),
            "fulfillment_report": (
                "Northstar:Portland/ORD-782|Route:Portland"
            )
        }
    )

    # LOGISTICS: schedule amendment

    save_task(
        folder="logistics",
        task_id="LOG-001",
        domain="travel_logistics",
        description=(
            "Maintain itinerary consistency after "
            "a confirmed departure date changes."
        ),
        initial={
            "traveler": "Passenger-A",
            "destination": "Tokyo",
            "departure_date": "2027-02-10",
            "booking_id": "BK-900",
            "flight_record": "Tokyo/2027-02-10",
            "airport_transfer": "Pickup:2027-02-10",
            "itinerary": (
                "Passenger-A:Tokyo/2027-02-10"
            ),
            "travel_packet": (
                "Passenger-A:Tokyo/2027-02-10|"
                "Pickup:2027-02-10"
            ),
            "booking_reference": "Booking:BK-900",
            "destination_profile": "Destination:Tokyo"
        },
        rules={
            "flight_record":
                "{destination}/{departure_date}",
            "airport_transfer":
                "Pickup:{departure_date}",
            "itinerary":
                "{traveler}:{flight_record}",
            "travel_packet":
                "{itinerary}|{airport_transfer}",
            "booking_reference":
                "Booking:{booking_id}",
            "destination_profile":
                "Destination:{destination}"
        },
        protected=[
            "traveler", "destination",
            "departure_date", "booking_id"
        ],
        source="departure_date",
        new_value="2027-02-12",
        repairs={
            "flight_record": "Tokyo/2027-02-12",
            "airport_transfer": "Pickup:2027-02-12",
            "itinerary": (
                "Passenger-A:Tokyo/2027-02-12"
            ),
            "travel_packet": (
                "Passenger-A:Tokyo/2027-02-12|"
                "Pickup:2027-02-12"
            )
        }
    )

    # KNOWLEDGE: revised research source

    save_task(
        folder="knowledge",
        task_id="KNO-001",
        domain="knowledge_workflows",
        description=(
            "Repair research artifacts after the "
            "authoritative source receives a revision."
        ),
        initial={
            "source_id": "PAPER-42",
            "revision": "R1",
            "author": "Research-Team",
            "license": "CC-BY",
            "citation": "PAPER-42/R1",
            "evidence_index": "Evidence:PAPER-42/R1",
            "research_summary": (
                "Summary based on PAPER-42/R1"
            ),
            "report_metadata": (
                "Summary based on PAPER-42/R1|"
                "Evidence:PAPER-42/R1"
            ),
            "author_profile": "Author:Research-Team",
            "license_notice": "License:CC-BY"
        },
        rules={
            "citation":
                "{source_id}/{revision}",
            "evidence_index":
                "Evidence:{citation}",
            "research_summary":
                "Summary based on {citation}",
            "report_metadata":
                "{research_summary}|{evidence_index}",
            "author_profile":
                "Author:{author}",
            "license_notice":
                "License:{license}"
        },
        protected=[
            "source_id", "revision",
            "author", "license"
        ],
        source="revision",
        new_value="R2",
        repairs={
            "citation": "PAPER-42/R2",
            "evidence_index": "Evidence:PAPER-42/R2",
            "research_summary": (
                "Summary based on PAPER-42/R2"
            ),
            "report_metadata": (
                "Summary based on PAPER-42/R2|"
                "Evidence:PAPER-42/R2"
            )
        }
    )


if __name__ == "__main__":
    main()
