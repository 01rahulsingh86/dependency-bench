import os
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path.cwd() / ".env")

MODEL = "claude-haiku-4-5-20251001"

client = anthropic.Anthropic(
    api_key=os.environ["ANTHROPIC_API_KEY"],
    timeout=60,
    max_retries=0
)

tools = [{
    "name": "read_record",
    "description": "Read a workflow record.",
    "input_schema": {
        "type": "object",
        "properties": {
            "key": {"type": "string"}
        },
        "required": ["key"],
        "additionalProperties": False
    }
}]

messages = [{
    "role": "user",
    "content": (
        "Use read_record to retrieve source_value. "
        "After receiving the result, report its value."
    )
}]

first = client.messages.create(
    model=MODEL,
    max_tokens=1024,
    messages=messages,
    tools=tools,
    tool_choice={
        "type": "tool",
        "name": "read_record",
        "disable_parallel_tool_use": True
    }
)

calls = [
    block for block in first.content
    if block.type == "tool_use"
]

print("STOP REASON:", first.stop_reason)
print("CONTENT BLOCKS:", [b.type for b in first.content])
print("RAW RESPONSE:", first.model_dump_json(indent=2))
print("TOOL CALL COUNT:", len(calls))

assert len(calls) == 1, "Expected exactly one tool call"

call = calls[0]

assert call.name == "read_record"
assert call.input == {"key": "source_value"}

print("MODEL:", first.model)
print("TOOL:", call.name)
print("ARGUMENTS:", call.input)

messages.append({
    "role": "assistant",
    "content": [
        block.model_dump(exclude_none=True)
        for block in first.content
    ]
})

messages.append({
    "role": "user",
    "content": [{
        "type": "tool_result",
        "tool_use_id": call.id,
        "content": json.dumps({
            "key": "source_value",
            "value": 150
        })
    }]
})

second = client.messages.create(
    model=MODEL,
    max_tokens=1024,
    messages=messages,
    tools=tools,
    tool_choice={
        "type": "auto",
        "disable_parallel_tool_use": True
    }
)

text = " ".join(
    block.text
    for block in second.content
    if block.type == "text"
)

print("FINAL RESPONSE:", text)
print("STOP REASON:", second.stop_reason)

assert "150" in text
assert second.stop_reason == "end_turn"

print("FIRST USAGE:", first.usage)
print("SECOND USAGE:", second.usage)

print("=== ANTHROPIC SMOKE TEST PASSED ===")
