from agents.symbolic_agent import SymbolicAgent


class WriteGuard:

    def __init__(self):
        self.solver = SymbolicAgent()

    def check(
        self,
        current_state,
        business_rules,
        key,
        proposed_value
    ):

        if key not in business_rules:

            return {
                "allowed": False,
                "reason": "protected_or_unknown_record"
            }

        current_value = current_state[key]

        if type(proposed_value) is not type(current_value):

            return {
                "allowed": False,
                "reason": "invalid_value_type"
            }

        if proposed_value == current_value:

            return {
                "allowed": False,
                "reason": "redundant_write"
            }

        expected = self.solver.solve(
            current_state,
            business_rules
        )[key]

        if proposed_value != expected:

            return {
                "allowed": False,
                "reason": "incorrect_value"
            }

        return {
            "allowed": True,
            "reason": "necessary_correct_write"
        }
