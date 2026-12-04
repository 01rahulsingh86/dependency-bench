import json
import os

from types import SimpleNamespace

from research_extensions.provider_factory_v3 import (
    create_provider_v3
)


class PilotResourceLimit(RuntimeError):
    pass


class BudgetProvider:

    def __init__(
        self,
        evidence_path,
        input_limit=750000,
        output_limit=50000,
        round_limit=160
    ):

        self.evidence_path = evidence_path

        self.input_limit = input_limit
        self.output_limit = output_limit
        self.round_limit = round_limit

        self.input_tokens = 0
        self.output_tokens = 0
        self.requests = 0
        self.stop_reason = None

    def log(self, event):

        with self.evidence_path.open("a") as f:

            f.write(json.dumps(event) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def check_budget(self):

        if self.input_tokens >= self.input_limit:

            self.stop_reason = "input_token_limit"

        elif self.output_tokens >= self.output_limit:

            self.stop_reason = "output_token_limit"

        elif self.requests >= self.round_limit:

            self.stop_reason = "request_limit"

        if self.stop_reason:

            self.log({
                "type": "resource_stop",
                "reason": self.stop_reason
            })

            raise PilotResourceLimit(
                self.stop_reason
            )

    def factory(self, model):

        client = create_provider_v3(model)

        original_create = (
            client.chat.completions.create
        )

        def create(*args, **kwargs):

            self.check_budget()

            self.requests += 1

            try:

                response = original_create(
                    *args, **kwargs
                )

            except Exception as exc:

                self.log({
                    "type": "request_error",
                    "request": self.requests,
                    "error_type": type(exc).__name__,
                    "error": str(exc)
                })

                raise

            self.log({
                "type": "model_response",
                "request": self.requests,
                "response": response.model_dump(
                    mode="json"
                )
            })

            usage = response.usage

            if (
                usage is None
                or usage.prompt_tokens is None
                or usage.prompt_tokens <= 0
                or usage.completion_tokens is None
                or usage.completion_tokens < 0
            ):

                self.stop_reason = (
                    "invalid_usage_accounting"
                )

                self.log({
                    "type": "accounting_error",
                    "request": self.requests
                })

                raise PilotResourceLimit(
                    self.stop_reason
                )

            self.input_tokens += usage.prompt_tokens
            self.output_tokens += usage.completion_tokens

            self.log({
                "type": "usage",
                "request": self.requests,
                "input_tokens": usage.prompt_tokens,
                "output_tokens": usage.completion_tokens,
                "cumulative_input_tokens":
                    self.input_tokens,
                "cumulative_output_tokens":
                    self.output_tokens
            })

            print(
                f"[USAGE] Requests={self.requests} "
                f"Input={self.input_tokens:,} "
                f"Output={self.output_tokens:,}",
                flush=True
            )

            return response

        return SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=create
                )
            )
        )
