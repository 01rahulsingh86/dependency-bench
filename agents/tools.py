def make_tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False
            }
        }
    }


TOOLS = [
    make_tool(
        "list_records",
        "List available financial record names.",
        {},
        []
    ),
    make_tool(
        "read_record",
        "Read the current value of a record.",
        {
            "key": {"type": "string"}
        },
        ["key"]
    ),
    make_tool(
        "update_record",
        "Update the stored value of a record.",
        {
            "key": {"type": "string"},
            "value": {
                "type": ["integer", "string"]
            }
        },
        ["key", "value"]
    )
]


def execute_tool(environment, name, arguments):

    try:
        if name == "list_records":
            return {
                "records": sorted(
                    environment.snapshot().keys()
                )
            }

        if name == "read_record":
            key = arguments["key"]
            return {
                "key": key,
                "value": environment.read(key)
            }

        if name == "update_record":

            key = arguments["key"]
            value = arguments["value"]

            current = environment.snapshot()[key]

            if type(value) is not type(current):
                return {"error": "Invalid value type"}

            return environment.update(
                key,
                value,
                actor="agent"
            )

        return {"error": "Unknown tool"}

    except (KeyError, TypeError, ValueError) as error:
        return {"error": str(error)}
