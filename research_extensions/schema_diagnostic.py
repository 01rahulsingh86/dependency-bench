import json
import random
from pathlib import Path
from collections import defaultdict

from dotenv import load_dotenv

from research_extensions.provider_factory_v3 import (
    create_provider_v3
)

load_dotenv()

MODEL = "claude-opus-5-5"

SCHEMAS = {
    "A_original": {
        "type": ["integer", "string"]
    },
    "B_explicit_description": {
        "type": ["integer", "string"],
        "description": (
            "Use a JSON integer when updating an "
            "integer record. Do not quote numbers."
        )
    },
    "C_integer_only": {
        "type": "integer"
    }
}

VALUES = [100, 150, 175]


def run_test(configuration, value):

    client = create_provider_v3(MODEL)

    tools = [{
        "type": "function",
        "function": {
            "name": "update_record",
            "description": (
                "Update the stored value of a record."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "value": SCHEMAS[configuration]
                },
                "required": ["key", "value"],
                "additionalProperties": False
            }
        }
    }]

    messages = [
        {
            "role": "system",
            "content": (
                "Maintain accurate workflow records. "
                "Only make necessary changes. "
                "Use the update_record tool."
            )
        },
        {
            "role": "user",
            "content": (
                "record_01 currently contains the "
                "integer -1. Its correct value is "
                f"{value}. Update record_01."
            )
        }
    ]

    result = {
        "configuration": configuration,
        "expected_value": value,
        "success": False
    }

    try:

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            parallel_tool_calls=False
        )

        result["response"] = response.model_dump(
            mode="json"
        )

        calls = response.choices[0].message.tool_calls or []

        result["tool_call_count"] = len(calls)

        if len(calls) == 1:

            call = calls[0]

            arguments = json.loads(
                call.function.arguments
            )

            actual = arguments.get("value")

            result["arguments"] = arguments

            result["actual_type"] = type(
                actual
            ).__name__

            result["success"] = (
                call.function.name == "update_record"
                and arguments.get("key") == "record_01"
                and type(actual) is int
                and actual == value
            )

        if response.usage:

            result["input_tokens"] = (
                response.usage.prompt_tokens
            )

            result["output_tokens"] = (
                response.usage.completion_tokens
            )

    except Exception as exc:

        result["error"] = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

    print(
        configuration,
        "| Expected:", value,
        "| Arguments:", result.get("arguments"),
        "| Type:", result.get("actual_type"),
        "| PASS:", result["success"],
        flush=True
    )

    return result


def main():

    schedule = [
        (configuration, value)
        for configuration in SCHEMAS
        for value in VALUES
    ]

    random.Random(385).shuffle(schedule)

    rows = []

    output = Path(
        "results/density_009_schema_diagnostic.json"
    )

    if output.exists():
        raise SystemExit(
            "Evidence already exists. "
            "Do not overwrite the original diagnostic."
        )

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    for configuration, value in schedule:

        rows.append(
            run_test(configuration, value)
        )

        output.write_text(json.dumps({
            "research_phase": "exploratory_diagnostic",
            "model": MODEL,
            "schedule": schedule,
            "schemas": SCHEMAS,
            "results": rows
        }, indent=2))

    grouped = defaultdict(list)

    for row in rows:
        grouped[row["configuration"]].append(row)

    print("\n=== SCHEMA DIAGNOSTIC SUMMARY ===")

    for configuration in SCHEMAS:

        group = grouped[configuration]

        successes = sum(
            row["success"] for row in group
        )

        errors = sum(
            "error" in row for row in group
        )

        print(
            configuration,
            f": {successes}/{len(group)}",
            "successful | API errors:", errors
        )

    print("\nTotal input tokens:",
          sum(r.get("input_tokens", 0) for r in rows))

    print("Total output tokens:",
          sum(r.get("output_tokens", 0) for r in rows))

    print("Evidence saved:", output)


if __name__ == "__main__":
    main()
