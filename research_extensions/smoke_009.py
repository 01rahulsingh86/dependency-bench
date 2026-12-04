import json
import time
from pathlib import Path

from dotenv import load_dotenv

from agents.providers.factory import create_provider

load_dotenv()

MODELS = [
    "gpt-6.2-sol",
    "claude-opus-5-5",
    "gemini-2.5-pro",
]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_record",
            "description": "Read a record by its key.",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string"
                    }
                },
                "required": ["key"],
                "additionalProperties": False
            }
        }
    }
]


def smoke_test(model):

    print(f"\n=== TESTING {model} ===")

    start = time.perf_counter()

    client = create_provider(model)

    messages = [
        {
            "role": "system",
            "content": (
                "Use exactly one tool call to read "
                "record_01. After receiving its result, "
                "return only the record value as text. "
                "Do not call another tool."
            )
        },
        {
            "role": "user",
            "content": "Read record_01."
        }
    ]

    result = {
        "requested_model": model,
        "status": "FAIL",
        "responses": []
    }

    try:

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            parallel_tool_calls=False
        )

        result["responses"].append(
            response.model_dump(mode="json")
        )

        message = response.choices[0].message
        calls = message.tool_calls or []

        assert len(calls) == 1, (
            f"Expected one tool call, got {len(calls)}"
        )

        call = calls[0]

        assert call.function.name == "read_record"

        arguments = json.loads(
            call.function.arguments
        )

        assert arguments == {
            "key": "record_01"
        }

        print("Tool call: PASS")
        print("Arguments:", arguments)

        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                call.model_dump()
            ]
        })

        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps({
                "key": "record_01",
                "value": 42
            })
        })

        followup = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            parallel_tool_calls=False
        )

        result["responses"].append(
            followup.model_dump(mode="json")
        )

        final_choice = followup.choices[0]
        final_message = final_choice.message

        assert not final_message.tool_calls
        assert final_choice.finish_reason == "stop"
        assert (
            final_message.content or ""
        ).strip() == "42"

        result["resolved_model"] = followup.model

        input_tokens = 0
        output_tokens = 0

        for item in [response, followup]:

            assert item.usage is not None, (
                "Missing token usage"
            )

            input_tokens += item.usage.prompt_tokens
            output_tokens += item.usage.completion_tokens

        result["input_tokens"] = input_tokens
        result["output_tokens"] = output_tokens
        result["status"] = "PASS"

        print("Tool-result continuation: PASS")
        print("Final answer: 42")
        print("Resolved model:", followup.model)
        print("Input tokens:", input_tokens)
        print("Output tokens:", output_tokens)

    except Exception as exc:

        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)

        print("FAIL:", type(exc).__name__)
        print(str(exc))

    result["latency_seconds"] = round(
        time.perf_counter() - start, 3
    )

    print("Latency:", result["latency_seconds"])

    return result


def main():

    results = []

    for model in MODELS:
        results.append(smoke_test(model))

    output = Path(
        "results/density_009_compatibility.json"
    )

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    output.write_text(
        json.dumps(results, indent=2)
    )

    print("\n=== COMPATIBILITY SUMMARY ===")

    for result in results:

        print(
            result["requested_model"],
            result["status"]
        )

    print("\nEvidence saved:", output)

    if any(r["status"] != "PASS" for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
