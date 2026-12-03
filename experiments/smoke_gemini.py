import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(dotenv_path=Path.cwd() / ".env")

MODEL = "gemini-3.5-flash-lite"

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

declaration = types.FunctionDeclaration(
    name="read_record",
    description="Read a workflow record.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "key": types.Schema(
                type=types.Type.STRING
            )
        },
        required=["key"]
    )
)

config = types.GenerateContentConfig(
    tools=[
        types.Tool(
            function_declarations=[declaration]
        )
    ],
    automatic_function_calling=(
        types.AutomaticFunctionCallingConfig(
            disable=True
        )
    ),
    max_output_tokens=2048
)

contents = [
    types.Content(
        role="user",
        parts=[
            types.Part.from_text(
                text=(
                    "Use read_record to retrieve "
                    "source_value. After receiving "
                    "the result, report its value."
                )
            )
        ]
    )
]

first = client.models.generate_content(
    model=MODEL,
    contents=contents,
    config=config
)

calls = first.function_calls or []

assert len(calls) == 1

call = calls[0]

assert call.name == "read_record"
assert dict(call.args) == {
    "key": "source_value"
}

print("REQUESTED MODEL:", MODEL)
print("MODEL VERSION:", first.model_version)
print("TOOL:", call.name)
print("ARGUMENTS:", call.args)

# Preserve native model content and metadata.
contents.append(
    first.candidates[0].content
)

response_part = types.Part.from_function_response(
    name=call.name,
    response={
        "key": "source_value",
        "value": 150
    }
)

if call.id:
    response_part.function_response.id = call.id

contents.append(
    types.Content(
        role="user",
        parts=[response_part]
    )
)

second = client.models.generate_content(
    model=MODEL,
    contents=contents,
    config=config
)

text = second.text or ""

print("FINAL RESPONSE:", text)
print("FINISH REASON:",
      second.candidates[0].finish_reason)

assert "150" in text
assert not second.function_calls

assert (
    second.candidates[0].finish_reason
    == types.FinishReason.STOP
)

print("FIRST USAGE:", first.usage_metadata)
print("SECOND USAGE:", second.usage_metadata)

print("=== GEMINI SMOKE TEST PASSED ===")
