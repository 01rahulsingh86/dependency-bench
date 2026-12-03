import json
import os
import time

from dotenv import load_dotenv
from agents.providers.factory import create_provider

from agents.general_tools import TOOLS, execute_tool
from agents.completion_verifier import CompletionVerifier
from agents.write_guard import WriteGuard


load_dotenv()


class MultiProviderAgent:

    def __init__(
        self,
        model=None,
        max_rounds=20,
        architecture="baseline"
    ):

        if architecture not in {
            "baseline", "verified", "guarded", "hybrid"
        }:
            raise ValueError("Unknown architecture")

        self.architecture = architecture

        self.verifier = (
            CompletionVerifier()
            if architecture in {"verified", "hybrid"}
            else None
        )

        self.guard = (
            WriteGuard()
            if architecture in {"guarded", "hybrid"}
            else None
        )

        self.model = model or os.getenv(
            "BENCHMARK_MODEL",
            "gpt-4.1-mini"
        )

        self.client = None

        self.max_rounds = max_rounds


    def run(self, environment, public_task, event_controller=None):

        self.client = create_provider(self.model)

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
                    "Report completion when finished. "
                    "Execute tools sequentially. "
                    "Issue at most one tool call per response. "
                    "Wait for its result before issuing "
                    "another tool call. "
                    "Never request multiple tool calls "
                    "in the same response."
                )
            },
            {
                "role": "user",
                "content": json.dumps(public_task)
            }
        ]

        trace = []

        rules = public_task["business_rules"]

        authoritative_sources = {
            key: value
            for key, value in environment.snapshot().items()
            if key not in rules
        }

        rejected_writes = []
        verification_history = []
        guard_checks = 0
        proposed_writes = 0
        input_tokens = 0
        output_tokens = 0
        tool_calls = 0
        resolved_model = None
        start = time.perf_counter()

        status = "max_rounds_exceeded"
        final_response = None
        infrastructure_error = None

        for round_number in range(
            1, self.max_rounds + 1
        ):

            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                    parallel_tool_calls=False
                )

            except Exception as exc:

                status = "infrastructure_error"

                trace.append({
                    "round": round_number,
                    "type": "infrastructure_error",
                    "error_type": type(exc).__name__,
                    "error_message": str(exc)
                })

                infrastructure_error = {
                    "type": type(exc).__name__,
                    "message": str(exc)
                }

                break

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

                if (
                    self.verifier is not None
                    and choice.finish_reason == "stop"
                ):

                    actual = environment.snapshot()

                    trusted_state = dict(actual)
                    trusted_state.update(authoritative_sources)

                    verification = self.verifier.verify(
                        trusted_state, rules
                    )

                    source_violations = [
                        key
                        for key, value
                        in authoritative_sources.items()
                        if actual[key] != value
                    ]

                    verification["source_violations"] = (
                        source_violations
                    )

                    verification["verified"] = (
                        verification["verified"]
                        and not source_violations
                    )

                    if (
                        event_controller is not None
                        and not event_controller.triggered
                    ):
                        verification["verified"] = False
                        verification["event_pending"] = True

                    verification_history.append({
                        "round": round_number,
                        **verification
                    })

                    trace.append({
                        "round": round_number,
                        "type": "completion_verification",
                        "result": verification
                    })

                    if not verification["verified"]:

                        messages.append({
                            "role": "user",
                            "content": json.dumps({
                                "system_feedback":
                                    "Completion rejected. "
                                    "Resolve the reported "
                                    "inconsistencies before "
                                    "attempting completion.",
                                "inconsistent_records": [
                                    item["record"]
                                    for item in verification[
                                        "inconsistent_records"
                                    ]
                                ],
                                "source_violations":
                                    source_violations,
                                "event_pending":
                                    verification.get(
                                        "event_pending", False
                                    )
                            })
                        })

                        continue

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

                    if name == "update_record":
                        proposed_writes += 1

                    if (
                        self.guard is not None
                        and name == "update_record"
                        and isinstance(arguments, dict)
                        and "key" in arguments
                        and "value" in arguments
                    ):

                        guard_checks += 1

                        trusted_state = environment.snapshot()
                        trusted_state.update(
                            authoritative_sources
                        )

                        decision = self.guard.check(
                            trusted_state,
                            rules,
                            arguments["key"],
                            arguments["value"]
                        )

                        if not decision["allowed"]:

                            result = {
                                "status": "rejected",
                                "reason": decision["reason"]
                            }

                            rejected_writes.append({
                                "round": round_number,
                                "arguments": arguments,
                                "reason": decision["reason"]
                            })

                        else:

                            result = execute_tool(
                                environment,
                                name,
                                arguments
                            )

                    else:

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

                        record = event.get("record")

                        if record in authoritative_sources:
                            authoritative_sources[record] = (
                                event["current_value"]
                            )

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
            "infrastructure_error": infrastructure_error,
            "architecture": self.architecture,
            "proposed_writes": proposed_writes,
            "guard_checks": guard_checks,
            "rejected_write_count": len(rejected_writes),
            "rejected_writes": rejected_writes,
            "verification_attempts": len(verification_history),
            "verification_history": verification_history,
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
