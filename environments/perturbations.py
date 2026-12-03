def apply_perturbation(environment, perturbation):

    key = perturbation["key"]
    new_value = perturbation["new_value"]

    before = environment.snapshot()

    result = environment.update(
        key,
        new_value,
        actor="environment"
    )

    after = environment.snapshot()

    return {
        "perturbation": perturbation,
        "before": before,
        "after": after,
        "result": result
    }
