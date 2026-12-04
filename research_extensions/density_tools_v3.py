from copy import deepcopy

from agents.general_tools import TOOLS


def get_density_tools(schema_variant="original"):

    tools = deepcopy(TOOLS)

    if schema_variant == "original":
        return tools

    if schema_variant != "integer_only":
        raise ValueError(
            f"Unknown schema variant: {schema_variant}"
        )

    for tool in tools:

        function = tool["function"]

        if function["name"] == "update_record":

            function["parameters"]["properties"]["value"] = {
                "type": "integer"
            }

    return tools
