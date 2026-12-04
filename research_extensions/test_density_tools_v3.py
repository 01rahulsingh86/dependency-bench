import pytest

from agents.general_tools import TOOLS

from research_extensions.density_tools_v3 import (
    get_density_tools
)


def value_schema(tools):

    for tool in tools:

        if tool["function"]["name"] == "update_record":

            return tool["function"]["parameters"][
                "properties"
            ]["value"]

    raise AssertionError("Missing update_record")


def test_original_schema_preserved():

    assert get_density_tools("original") == TOOLS


def test_integer_only_schema():

    tools = get_density_tools("integer_only")

    assert value_schema(tools) == {
        "type": "integer"
    }


def test_original_not_mutated():

    get_density_tools("integer_only")

    assert value_schema(TOOLS) == {
        "type": ["integer", "string"]
    }


def test_unknown_variant():

    with pytest.raises(ValueError):

        get_density_tools("unknown")
