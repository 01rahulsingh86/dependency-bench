import json

from openai import OpenAI

from agents.providers.base import (
    ToolCall,
    ProviderResponse,
    normalize_stop
)


class OpenAIResponsesProvider:

    def __init__(self):

        self.client = OpenAI(
            timeout=180,
            max_retries=0
        )

        self.previous_response_id = None
        self.cursor = 0
        self.usage_history = []


    def create(
        self, model, messages, tools, **kwargs
    ):

        instructions = "\n".join(
            m["content"]
            for m in messages
            if m["role"] == "system"
        )

        native_tools = [
            {
                "type": "function",
                "name": t["function"]["name"],
                "description":
                    t["function"]["description"],
                "parameters":
                    t["function"]["parameters"],
                "strict": False
            }
            for t in tools
        ]

        inputs = []

        for message in messages[self.cursor:]:

            role = message["role"]

            if role == "system":
                continue

            if role == "user":

                inputs.append({
                    "role": "user",
                    "content": message["content"]
                })

            elif role == "tool":

                inputs.append({
                    "type": "function_call_output",
                    "call_id":
                        message["tool_call_id"],
                    "output": message["content"]
                })

            elif role == "assistant":

                raise RuntimeError(
                    "Unexpected assistant history entry"
                )

        settings = {
            "model": model,
            "instructions": instructions,
            "input": inputs,
            "tools": native_tools,
            "parallel_tool_calls": False,
            "reasoning": {"effort": "medium"},
            "max_output_tokens": 4096,
            "store": True
        }

        if self.previous_response_id:

            settings["previous_response_id"] = (
                self.previous_response_id
            )

        response = self.client.responses.create(
            **settings
        )

        self.previous_response_id = response.id
        self.cursor = len(messages) + 1

        calls = [
            ToolCall(
                id=item.call_id,
                name=item.name,
                arguments=json.loads(
                    item.arguments
                )
            )
            for item in response.output
            if item.type == "function_call"
        ]

        if response.status == "completed":

            reason, calls = normalize_stop(
                "stop", calls
            )

        elif response.status == "incomplete":

            reason = "length"
            calls = []

        else:

            reason = response.status
            calls = []

        usage = response.usage

        if usage is None:
            raise RuntimeError(
                "Missing Responses API token usage"
            )

        self.usage_history.append(
            usage.model_dump(mode="json")
        )

        return ProviderResponse(
            model=response.model,
            text=response.output_text or None,
            calls=calls,
            finish_reason=reason,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            raw=response.model_dump(mode="json")
        )
