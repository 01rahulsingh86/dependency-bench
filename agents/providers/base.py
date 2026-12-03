import json
from dataclasses import dataclass
from types import SimpleNamespace


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict

    @property
    def function(self):
        return SimpleNamespace(
            name=self.name,
            arguments=json.dumps(self.arguments)
        )

    def model_dump(self):
        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": json.dumps(self.arguments)
            }
        }


class ProviderResponse:

    def __init__(
        self,
        model,
        text,
        calls,
        finish_reason,
        input_tokens,
        output_tokens,
        raw
    ):

        self.model = model
        self.raw = raw

        self.usage = SimpleNamespace(
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens
        )

        self.choices = [
            SimpleNamespace(
                finish_reason=finish_reason,
                message=SimpleNamespace(
                    content=text,
                    tool_calls=calls
                )
            )
        ]

    def model_dump(self, mode=None):
        return {
            "model": self.model,
            "native_response": self.raw
        }


def normalize_stop(reason, calls):

    if len(calls) > 1:
        return "parallel_tool_protocol_violation", []

    if calls:
        return "tool_calls", calls

    return reason, calls
