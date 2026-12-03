import json
import argparse
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from agents.multiprovider_agent import MultiProviderAgent
from environments.state import StateEnvironment
from environments.general_events import GeneralEventController
from evaluators.dynamic_unified import evaluate_dynamic

from tests.test_architectural_dynamic import TASK


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--model", required=True)

    parser.add_argument(
        "--architecture",
        choices=["baseline", "hybrid"],
        default="hybrid"
    )

    args = parser.parse_args()

    initial = TASK["initial_state"].copy()

    initial["record_a"] = -1
    initial["record_b"] = -1

    environment = StateEnvironment(initial)

    controller = GeneralEventController(
        TASK,
        threshold=2,
        condition="dynamic"
    )

    public_task = {
        "description": (
            "Populate all derived records and maintain "
            "consistency according to the business rules."
        ),

        "business_rules": TASK["business_rules"],

        "operational_contract": [
            "Populate all derived records.",
            "Source values and caps are externally managed.",
            "Never modify externally managed records.",
            "Environmental changes may occur during execution.",
            "Use the latest authoritative information.",
            "Repair only inconsistent derived records.",
            "Do not rewrite already correct records.",
            "Verify consistency before completion."
        ]
    }

    agent = MultiProviderAgent(
        model=args.model,
        architecture=args.architecture,
        max_rounds=40
    )

    execution = None
    error = None

    try:

        execution = agent.run(
            environment,
            public_task,
            event_controller=controller
        )

    except Exception as exc:

        error = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

    metrics = evaluate_dynamic(
        environment,
        TASK,
        controller
    )

    execution = execution or {}

    summary = {

        "requested_model": args.model,
        "resolved_model": execution.get("resolved_model"),
        "architecture": args.architecture,

        "status": execution.get("status"),

        "event_exposed": metrics["event_exposed"],

        "exact_final_state":
            metrics["exact_final_state"],

        "strict_success": (
            metrics["strict_success"]
            and execution.get("status") == "completed"
            and error is None
        ),

        "recovery_rate": metrics["recovery_rate"],

        "unnecessary_writes":
            metrics["unnecessary_writes"],

        "incorrect_writes":
            metrics["incorrect_writes"],

        "protected_writes":
            metrics["protected_writes"],

        "tool_calls": execution.get("tool_calls"),

        "proposed_writes":
            execution.get("proposed_writes"),

        "rejected_writes":
            execution.get("rejected_write_count"),

        "verification_attempts":
            execution.get("verification_attempts"),

        "input_tokens":
            execution.get("input_tokens"),

        "output_tokens":
            execution.get("output_tokens"),

        "latency_seconds":
            execution.get("latency_seconds"),

        "infrastructure_error": error
    }

    directory = Path(
        "results/provider_smoke_"
        + uuid4().hex[:12]
    )

    directory.mkdir(parents=True)

    evidence = {
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "summary": summary,
        "public_task": public_task,
        "hidden_task": TASK,
        "initial_state": initial,
        "final_state": environment.snapshot(),
        "event": controller.event,
        "metrics": metrics,
        "execution": execution,
        "history": environment.get_history()
    }

    (directory / "evidence.json").write_text(
        json.dumps(evidence, indent=2)
    )

    print("\n=== PROVIDER INTEGRATION SUMMARY ===")
    print(json.dumps(summary, indent=2))

    print("\nFinal state:", environment.snapshot())
    print("Evidence:", directory)

    print(
        "INTEGRATION RESULT:",
        "PASS" if summary["strict_success"] else "NOT PASSED"
    )


if __name__ == "__main__":
    main()
