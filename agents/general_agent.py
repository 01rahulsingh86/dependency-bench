import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

from agents.general_tools import TOOLS, execute_tool


load_dotenv()


class GeneralAgent:

    def __init__(self, model=None, max_rounds=20):

        self.model = model or os.getenv(
            "BENCHMARK_MODEL",
            "gpt-4.1-mini"
        )

        self.client = OpenAI(
            timeout=60.0,
            max_retries=0
        )

        self.max_rounds = max_rounds


    def run(self, environment, public_task, event_controller=None):

        messages = [
            {
                "role": "system",
                "content": (
                    "You are an autonomous workflow operations agent. "
                    "Maintain accurate records according "
                    "to the supplied business rules. "
                    "Use tools to inspect and modify "
                    "the environment. "
                    "Only make necessary changes. "
                    "Do not change externally supplied "
                    "source information. "
                    "Report completion when finished."
                )
            },
            {
                "role": "user",
                "content": json.dumps(public_task)
            }
        ]

        trace = []
        input_tokens = 0
        output_tokens = 0
        tool_calls = 0
        resolved_model = None
        start = time.perf_counter()

        status = "max_rounds_exceeded"
        final_response = None

        for round_number in range(
            1, self.max_rounds + 1
        ):

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                parallel_tool_calls=False
            )

            resolved_model = response.model

            if response.usage:
                input_tokens += response.usage.prompt_tokens
                output_tokens += (
                    response.usage.completion_tokens
                )

            choice = response.choices[0]
            message = choice.message

            messages.append({
                "role": "assistant",
                "content": message.content,
                **(
                    {
                        "tool_calls": [
                            call.model_dump()
                            for call in message.tool_calls
                        ]
                    }
                    if message.tool_calls else {}
                )
            })

            trace.append({
                "round": round_number,
                "type": "model_response",
                "response": response.model_dump(
                    mode="json"
                )
            })

            if not message.tool_calls:
                final_response = message.content
                status = (
                    "completed"
                    if choice.finish_reason == "stop"
                    else choice.finish_reason
                )
                break

            for call in message.tool_calls:

                name = call.function.name

                try:
                    arguments = json.loads(
                        call.function.arguments
                    )

                    result = execute_tool(
                        environment,
                        name,
                        arguments
                    )

                except json.JSONDecodeError:
                    arguments = {}
                    result = {
                        "error": "Invalid JSON arguments"
                    }

                if event_controller is not None:
                    event = event_controller.after_tool(
                        environment,
                        name,
                        arguments,
                        result,
                        round_number
                    )

                    if event is not None:
                        result = {
                            **result,
                            "environment_event": event
                        }

                        print(
                            "[ENVIRONMENT EVENT] "
                            + json.dumps(event)
                        )

                tool_calls += 1

                trace.append({
                    "round": round_number,
                    "type": "tool_call",
                    "tool": name,
                    "arguments": arguments,
                    "result": result
                })

                print(
                    f"[Round {round_number}] "
                    f"{name}({arguments})"
                )

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result)
                })

        return {
            "requested_model": self.model,
            "resolved_model": resolved_model,
            "status": status,
            "final_response": final_response,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "tool_calls": tool_calls,
            "latency_seconds": round(
                time.perf_counter() - start, 3
            ),
            "trace": trace,
            "messages": messages
        }
