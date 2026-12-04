import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    timeout=180,
    max_retries=0
)

MODEL = "gpt-6.2-sol"

TOOLS = [{
    "type": "function",
    "name": "read_record",
    "description": "Read a record by its key.",
    "parameters": {
        "type": "object",
        "properties": {
            "key": {"type": "string"}
        },
        "required": ["key"],
        "additionalProperties": False
    },
    "strict": True
}]

INSTRUCTIONS = (
    "Call read_record exactly once to read record_01. "
    "After receiving the result, return only its value."
)

settings = {
    "model": MODEL,
    "instructions": INSTRUCTIONS,
    "tools": TOOLS,
    "parallel_tool_calls": False,
    "reasoning": {"effort": "medium"},
    "max_output_tokens": 4096,
    "store": True
}

first = client.responses.create(
    **settings,
    input="Read record_01."
)

calls = [
    item for item in first.output
    if item.type == "function_call"
]

assert len(calls) == 1
call = calls[0]

assert call.name == "read_record"
assert json.loads(call.arguments) == {
    "key": "record_01"
}

print("Tool call: PASS")
print("Arguments:", call.arguments)

second = client.responses.create(
    **settings,
    previous_response_id=first.id,
    input=[{
        "type": "function_call_output",
        "call_id": call.call_id,
        "output": json.dumps({
            "key": "record_01",
            "value": 42
        })
    }]
)

assert second.status == "completed"
assert not any(
    item.type == "function_call"
    for item in second.output
)
assert second.output_text.strip() == "42"

print("Tool continuation: PASS")
print("Final answer:", second.output_text)
print("Resolved model:", second.model)

for index, response in enumerate(
    [first, second], start=1
):
    print(
        f"Request {index} usage:",
        response.usage.model_dump()
    )

output = Path(
    "results/density_009_openai_responses_smoke.json"
)

output.parent.mkdir(
    parents=True, exist_ok=True
)

output.write_text(json.dumps({
    "status": "PASS",
    "settings": settings,
    "responses": [
        first.model_dump(mode="json"),
        second.model_dump(mode="json")
    ]
}, indent=2))

print("Evidence saved:", output)
print("GPT-6.2 Sol Responses API: PASS")
