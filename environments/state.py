from copy import deepcopy


class StateEnvironment:

    def __init__(self, initial_state):
        self.state = deepcopy(initial_state)
        self.initial_state = deepcopy(initial_state)
        self.history = []

    def read(self, key):
        if key not in self.state:
            raise KeyError(f"Unknown field: {key}")

        self.history.append({
            "action": "read",
            "key": key,
            "value": deepcopy(self.state[key])
        })

        return deepcopy(self.state[key])

    def update(self, key, value, actor="agent"):
        if key not in self.state:
            raise KeyError(f"Unknown field: {key}")

        old_value = deepcopy(self.state[key])
        self.state[key] = deepcopy(value)

        self.history.append({
            "action": "update",
            "actor": actor,
            "key": key,
            "old_value": old_value,
            "new_value": deepcopy(value)
        })

        return {
            "status": "updated",
            "key": key,
            "old_value": old_value,
            "new_value": deepcopy(value)
        }

    def snapshot(self):
        return deepcopy(self.state)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.state = deepcopy(self.initial_state)
        self.history = []
