import os
import json

from google import genai
from google.genai import types

from agents.providers.base import (
    ToolCall,
    ProviderResponse,
    normalize_stop
)


class GeminiProviderV3:

    def __init__(self):

        self.client = genai.Client(
            api_key=os.environ["GEMINI_API_KEY"],
            http_options=types.HttpOptions(
                timeout=180000
            )
        )

        self.history = []
        self.cursor = 0
        self.pending = {}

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

                self.history.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=message["content"]
                            )
                        ]
                    )
                )

            elif role == "tool":

                call_id = message["tool_call_id"]
                call = self.pending.pop(call_id)

                part = types.Part.from_function_response(
                    name=call.name,
                    response=json.loads(
                        message["content"]
                    )
                )

                if call.id:
                    part.function_response.id = call.id

                self.history.append(
                    types.Content(
                        role="user",
                        parts=[part]
                    )
                )

            elif role == "assistant":

                raise RuntimeError(
                    "Unexpected assistant history entry"
                )

        declarations = []

        for tool in tools:

            function = tool["function"]

            declarations.append(
                types.FunctionDeclaration(
                    name=function["name"],
                    description=function["description"],
                    parameters_json_schema=(
                        function["parameters"]
                    )
                )
            )

        config = types.GenerateContentConfig(
            system_instruction=system,
            tools=[
                types.Tool(
                    function_declarations=declarations
                )
            ],
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
            max_output_tokens=4096
        )

        response = self.client.models.generate_content(
            model=model,
            contents=self.history,
            config=config
        )

        if not response.candidates:
            raise RuntimeError(
                "Gemini returned no candidates"
            )

        candidate = response.candidates[0]

        if candidate.content is not None:

            # Preserve original content, including
            # native function calls and signatures.
            self.history.append(candidate.content)

        self.cursor = len(messages) + 1

        calls = []

        for index, call in enumerate(
            response.function_calls or []
        ):

            call_id = (
                call.id
                or f"call_{self.cursor}_{index}"
            )

            self.pending[call_id] = call

            calls.append(
                ToolCall(
                    id=call_id,
                    name=call.name,
                    arguments=dict(call.args or {})
                )
            )

        reason = getattr(
            candidate.finish_reason,
            "value",
            str(candidate.finish_reason)
        )

        reason = {
            "STOP": "stop",
            "MAX_TOKENS": "length"
        }.get(reason, reason.lower())

        if reason != "stop":
            calls = []
        else:
            reason, calls = normalize_stop(
                reason, calls
            )

        text = "\n".join(
            part.text
            for part in (
                (candidate.content.parts or [])
                if candidate.content else []
            )
            if part.text and not part.thought
        )

        usage = response.usage_metadata

        input_tokens = (
            usage.prompt_token_count or 0
        ) if usage else 0

        output_tokens = (
            (usage.candidates_token_count or 0)
            + (usage.thoughts_token_count or 0)
        ) if usage else 0

        return ProviderResponse(
            model=response.model_version or model,
            text=text or None,
            calls=calls,
            finish_reason=reason,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            raw=response.model_dump(mode="json")
        )
