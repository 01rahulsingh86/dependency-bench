def initialize_dynamic(task):

    initial = task["initial_state"].copy()
    expected = task["expected_state"]

    for key in task["business_rules"]:

        value = initial[key]

        if type(value) is str:
            sentinel = ""

        elif type(value) is int:
            sentinel = -1

        else:
            raise ValueError(
                f"Unsupported record type: {key}"
            )

        if sentinel in (value, expected[key]):
            raise ValueError(
                f"Initialization conflict: {key}"
            )

        initial[key] = sentinel

    return initial
