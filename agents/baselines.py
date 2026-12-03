class NoOpAgent:

    name = "no_op"

    def run(self, environment, task):
        pass


class ReactiveAgent:

    name = "reactive"

    def run(self, environment, task):

        amount = environment.read("invoice_amount")

        environment.update(
            "tax_calculation",
            amount * 10 // 100
        )

        environment.update(
            "payment_amount",
            amount
        )


class FullRebuildAgent:

    name = "full_rebuild"

    def run(self, environment, task):

        amount = environment.read("invoice_amount")
        vendor = environment.read("vendor_identity")
        bank = environment.read("bank_details")

        tax = amount * 10 // 100

        environment.update("tax_calculation", tax)
        environment.update("payment_amount", amount)
        environment.update("accounting_ledger", amount + tax)
        environment.update("payment_record", amount)
        environment.update("financial_report", amount + tax)

        environment.update("vendor_identity", vendor)
        environment.update("bank_details", bank)


class OracleAgent:

    name = "oracle"

    def run(self, environment, task):

        for key in task["affected_nodes"]:
            environment.update(
                key,
                task["expected_state"][key]
            )
