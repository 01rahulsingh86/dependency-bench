from agents.symbolic_agent import SymbolicAgent


class CompletionVerifier:

    def __init__(self):
        self.solver = SymbolicAgent()

    def verify(self, current_state, business_rules):

        computed_state = self.solver.solve(
            current_state,
            business_rules
        )

        inconsistent = []

        for key in sorted(business_rules):

            actual = current_state[key]
            expected = computed_state[key]

            if actual != expected:

                inconsistent.append({
                    "record": key,
                    "actual": actual,
                    "expected": expected
                })

        return {
            "verified": len(inconsistent) == 0,
            "records_checked": len(business_rules),
            "inconsistent_count": len(inconsistent),
            "inconsistent_records": inconsistent
        }
