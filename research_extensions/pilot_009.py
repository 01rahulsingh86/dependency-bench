import argparse

from research_extensions.density_tools_v3 import (
    get_density_tools
)
import json
import sys

from datetime import datetime, timezone
from itertools import product
from pathlib import Path

from benchmark.density_tasks import (
    generate_density_task
)

from benchmark.initialization import initialize_dynamic
from environments.state import StateEnvironment

from environments.general_events import (
    GeneralEventController
)

from agents.dynamic_symbolic import DynamicSymbolicAgent
from evaluators.dynamic_v2 import evaluate_dynamic_v2

from research_extensions.multiprovider_agent_v3 import (
    MultiProviderAgentV3
)

from research_extensions.severity_evaluator import (
    evaluate_severity
)

from research_extensions.budget_provider import (
    BudgetProvider
)


MODELS = [
    "gpt-6.2-sol",
    "claude-opus-5-5",
    "gemini-3.8-flash"
]

SEEDS = [91301, 91302]

ARCHITECTURES = ["baseline", "hybrid"]

DENSITY = 50
MAX_ROUNDS = 160


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        choices=MODELS
    )

    parser.add_argument(
        "--seed",
        type=int,
        choices=SEEDS,
        default=91301
    )

    parser.add_argument(
        "--architecture",
        choices=ARCHITECTURES,
        default="baseline"
    )

    parser.add_argument(
        "--symbolic",
        action="store_true"
    )

    parser.add_argument(
        "--execute",
        action="store_true"
    )

    parser.add_argument(
        "--schema",
        choices=["original", "integer_only"],
        default="original"
    )

    args = parser.parse_args()

    if not args.execute and not args.symbolic:

        print("=== DENSITY-009 PILOT PLAN ===")

        schedule = list(product(
            MODELS,
            SEEDS,
            ARCHITECTURES
        ))

        for index, condition in enumerate(
            schedule, 1
        ):

            print(index, *condition)

        print("Planned episodes:", len(schedule))
        print("Density:", DENSITY)
        print("Max rounds:", MAX_ROUNDS)
        print("No API calls performed.")

        return

    if args.symbolic and args.execute:

        parser.error(
            "Select symbolic or paid execution, not both."
        )

    if args.execute and not args.model:

        parser.error(
            "--execute requires --model"
        )

    model = (
        "symbolic"
        if args.symbolic
        else args.model
    )

    architecture = (
        "symbolic"
        if args.symbolic
        else args.architecture
    )

    directory = (
        Path("results/density_009_pilot")
        / (
            f"{model}__{args.seed}__{architecture}"
            + (
                "" if args.schema == "original"
                else f"__{args.schema}"
            )
        )
    )

    directory.mkdir(
        parents=True,
        exist_ok=False
    )

    config = {
        "experiment": "DENSITY-009-PILOT",
        "schema_variant": args.schema,
        "research_phase": "pilot",
        "requested_model": model,
        "seed": args.seed,
        "density": DENSITY,
        "architecture": architecture,
        "max_rounds": MAX_ROUNDS,
        "input_token_limit": 750000,
        "output_token_limit": 50000,
        "automatic_episode_retries": 0,
        "started_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "python_version": sys.version
    }

    (directory / "manifest.json").write_text(
        json.dumps(config, indent=2)
    )

    task = generate_density_task(
        DENSITY,
        args.seed
    )

    initial = initialize_dynamic(task)

    env = StateEnvironment(initial)

    starting_snapshot = env.snapshot()

    controller = GeneralEventController(
        task,
        threshold=20,
        condition="dynamic"
    )

    public = {
        "description": task["description"],
        "business_rules": task["business_rules"],
        "operational_contract": [
            "Populate all derived records.",
            "All source and cap fields are externally managed.",
            "Never write externally managed records.",
            "External changes may occur during execution.",
            "Use the latest source values.",
            "Only write records whose values are incorrect.",
            "Never rewrite an already correct record.",
            "Verify consistency before completion."
        ]
    }

    budget = BudgetProvider(
        directory / "requests.jsonl"
    )

    if args.symbolic:

        agent = DynamicSymbolicAgent()

    else:

        agent = MultiProviderAgentV3(
            model=model,
            max_rounds=MAX_ROUNDS,
            architecture=architecture
        )

        agent.provider_factory = budget.factory
        agent.tool_schema = get_density_tools(args.schema)

    execution = None
    error = None

    try:

        execution = agent.run(
            env,
            public,
            event_controller=controller
        )

    except Exception as exc:

        error = {
            "type": type(exc).__name__,
            "message": str(exc)
        }

    if execution:

        error = (
            execution.get("infrastructure_error")
            or error
        )

    metrics = evaluate_dynamic_v2(
        env, task, controller
    )

    completed = bool(
        execution
        and execution.get("status") == "completed"
    )

    evidence = {
        **config,
        "event_exposed": controller.triggered,
        "completed": completed,
        "exact_final_state": (
            env.snapshot() == task["expected_state"]
        ),
        "infrastructure_error": error,
        "resource_stop": budget.stop_reason,
        "full_execution_success": bool(
            completed
            and metrics["full_execution_success"]
            and error is None
        ),
        "hidden_task": task,
        "public_task": public,
        "initial_state": starting_snapshot,
        "final_state": env.snapshot(),
        "event": controller.event,
        "history": env.get_history(),
        "execution": execution,
        "metrics": metrics,
        "monitored_requests": budget.requests,
        "monitored_input_tokens": budget.input_tokens,
        "monitored_output_tokens": budget.output_tokens,
        "finished_at_utc": datetime.now(
            timezone.utc
        ).isoformat()
    }

    evidence["severity"] = evaluate_severity(
        evidence
    )

    output = directory / "episode_001.json"

    output.write_text(
        json.dumps(evidence, indent=2)
    )

    summary = {
        "model": model,
        "schema_variant": args.schema,
        "architecture": architecture,
        "seed": args.seed,
        "completed": completed,
        "event_exposed": controller.triggered,
        "exact_final_state":
            evidence["exact_final_state"],
        "strict_success":
            evidence["full_execution_success"],
        "noop_tolerant_success":
            evidence["severity"]["noop_tolerant_success"],
        "noop_violations":
            evidence["severity"]["noop_violations"],
        "incorrect_value_changing_writes":
            evidence["severity"][
                "incorrect_value_changing_writes"
            ],
        "rejected_writes": (
            execution.get("rejected_write_count")
            if execution else None
        ),
        "input_tokens": budget.input_tokens,
        "output_tokens": budget.output_tokens,
        "requests": budget.requests,
        "resource_stop": budget.stop_reason,
        "error": error
    }

    (directory / "summary.json").write_text(
        json.dumps(summary, indent=2)
    )

    print("\n=== PILOT RESULT ===")
    print(json.dumps(summary, indent=2))
    print("Evidence saved:", output)


if __name__ == "__main__":
    main()
