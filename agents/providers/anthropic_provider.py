import os
import anthropic

from agents.providers.base import (
    ToolCall,
    ProviderResponse,
    normalize_stop
)


class AnthropicProvider:

    def __init__(self):

        self.client = anthropic.Anthropic(
            api_key=os.environ["ANTHROPIC_API_KEY"],
            timeout=60,
            max_retries=0
        )

        self.history = []
        self.cursor = 0

    def create(self, model, messages, tools, **kwargs):

        system = "\n".join(
            m["content"]
            for m in messages
            if m["role"] == "system"
        )

        for message in messages[self.cursor:]:

            role = message["role"]

            if role == "system":
                continue

            if role == "user":

                self.history.append({
                    "role": "user",
                    "content": message["content"]
                })

            elif role == "tool":

                self.history.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id":
                            message["tool_call_id"],
                        "content": message["content"]
                    }]
                })

            elif role == "assistant":

                raise RuntimeError(
                    "Unexpected assistant history entry"
                )

        native_tools = [
            {
                "name": t["function"]["name"],
                "description":
                    t["function"]["description"],
                "input_schema":
                    t["function"]["parameters"]
            }
            for t in tools
        ]

        response = self.client.messages.create(
            model=model,
            system=system,
            messages=self.history,
            tools=native_tools,
            max_tokens=4096,
            tool_choice={
                "type": "auto",
                "disable_parallel_tool_use": True
            }
        )

        self.history.append({
            "role": "assistant",
            "content": [
                b.model_dump(exclude_none=True)
                for b in response.content
            ]
        })

        # The shared agent will append its normalized
        # assistant message immediately after this call.
        self.cursor = len(messages) + 1

        calls = [
            ToolCall(
                id=b.id,
                name=b.name,
                arguments=dict(b.input)
            )
            for b in response.content
            if b.type == "tool_use"
        ]

        text = "\n".join(
            b.text
            for b in response.content
            if b.type == "text"
        )

        reason = {
            "end_turn": "stop",
            "max_tokens": "length"
        }.get(
            response.stop_reason,
            response.stop_reason
        )

        if reason in {"length", "refusal"}:
            calls = []
        else:
            reason, calls = normalize_stop(
                reason, calls
            )

        usage = response.usage

        input_tokens = (
            usage.input_tokens
            + (
                getattr(
                    usage,
                    "cache_read_input_tokens",
                    0
                ) or 0
            )
            + (
                getattr(
                    usage,
                    "cache_creation_input_tokens",
                    0
                ) or 0
            )
        )

        return ProviderResponse(
            model=response.model,
            text=text or None,
            calls=calls,
            finish_reason=reason,
            input_tokens=input_tokens,
            output_tokens=usage.output_tokens,
            raw=response.model_dump(mode="json")
        )
