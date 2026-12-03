import argparse
import json
import random
import uuid

from pathlib import Path

from benchmark.density_tasks import (
    generate_density_task,
    DENSITIES
)

from benchmark.initialization import (
    initialize_dynamic
)

from environments.state import StateEnvironment

from environments.general_events import (
    GeneralEventController
)

from agents.dynamic_symbolic import (
    DynamicSymbolicAgent
)

from evaluators.dynamic_unified import (
    evaluate_dynamic
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--agent",
        choices=["symbolic", "llm"],
        default="symbolic"
    )

    parser.add_argument("--model")

    parser.add_argument(
        "--seeds",
        nargs="+",
        type=int,
        default=[42]
    )

    parser.add_argument(
        "--densities",
        nargs="+",
        type=int,
        choices=DENSITIES,
        default=DENSITIES
    )

    parser.add_argument(
        "--strategy",
        choices=["control", "structured"],
        default="control"
    )

    args = parser.parse_args()

    schedule = [
        (seed, density)
        for seed in args.seeds
        for density in args.densities
    ]

    random.Random(42).shuffle(schedule)

    directory = Path(
        "results/density_004_" + args.strategy + "_"
        + uuid.uuid4().hex[:12]
    )

    directory.mkdir(parents=True)

    manifest = {
        "experiment": "DENSITY-004",
        "strategy": args.strategy,
        "agent": args.agent,
        "requested_model": args.model,
        "protocol": "late_announced_change",
        "schedule": schedule
    }

    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2)
    )

    summaries = []

    for index, (seed, density) in enumerate(
        schedule, 1
    ):

        task = generate_density_task(
            density, seed
        )

        initial = initialize_dynamic(task)
        env = StateEnvironment(initial)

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

        if args.strategy == "structured":

            public["operational_contract"].extend([
                "After an external source change, "
                "start a fresh recovery checklist.",

                "Evaluate every derived record "
                "individually using its business rule.",

                "For each record, determine the exact "
                "expected value from the latest sources.",

                "A record is correct only when its stored "
                "value equals its computed expected value.",

                "Do not infer that a record is correct "
                "merely because its value satisfies an "
                "upper or lower bound.",

                "If the stored and expected values differ, "
                "perform the necessary update.",

                "If the values are equal, do not write.",

                "Track which records have been verified "
                "against the latest source values.",

                "A successful update establishes the "
                "written value unless another external "
                "change invalidates that information.",

                "Do not repeatedly verify records already "
                "established as correct without new evidence.",

                "Complete only after every derived record "
                "has been accounted for and all required "
                "repairs have been executed."
            ])

        if args.agent == "symbolic":

            agent = DynamicSymbolicAgent()

        else:

            from agents.general_agent import GeneralAgent

            agent = GeneralAgent(
                model=args.model,
                max_rounds=160
            )

        print(
            f"\nEPISODE {index}/{len(schedule)}"
            f" | Density={density}%"
            f" | Seed={seed}",
            flush=True
        )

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

        metrics = evaluate_dynamic(
            env, task, controller
        )

        completed = bool(
            execution
            and execution["status"] == "completed"
        )

        affected = set(task["affected_nodes"])
        preserved = set(task["unchanged_nodes"])

        post_writes = []

        if controller.triggered:

            boundary = (
                controller.event["history_index"]
            )

            post_writes = [
                e for e in env.get_history()[boundary:]
                if e["action"] == "update"
                and e.get("actor") == "agent"
            ]

        touched = {
            e["key"] for e in post_writes
        }

        overreach = touched & preserved

        necessary_correct = sum(
            e["key"] in affected
            and e["old_value"]
                != task["expected_state"][e["key"]]
            and e["new_value"]
                == task["expected_state"][e["key"]]
            for e in post_writes
        )

        # Recovery metrics are undefined if the
        # required environmental event never occurred.

        summary = {
            "episode": index,
            "strategy": args.strategy,
            "seed": seed,
            "density": density,
            "resolved_model": (
                execution.get("resolved_model")
                if execution else None
            ),
            "event_exposed": controller.triggered,
            "completed": completed,
            "required_repairs": len(affected),
            "value_preserving_records": len(preserved),
            "exact_final_state": (
                env.snapshot() == task["expected_state"]
            ),
            "strict_success": bool(
                completed
                and metrics["strict_success"]
            ),
            "trajectory_success": bool(
                completed
                and metrics["trajectory_success"]
            ),
            "post_event_writes": (
                len(post_writes)
                if controller.triggered else None
            ),
            "unnecessary_writes": (
                metrics["unnecessary_writes"]
                if controller.triggered else None
            ),
            "preserved_records_touched": (
                len(overreach)
                if controller.triggered else None
            ),
            "overreach_rate": (
                len(overreach) / len(preserved)
                if preserved and controller.triggered
                else None
            ),
            "recovery_write_precision": (
                necessary_correct / len(post_writes)
                if post_writes else None
            ),
            "recovery_rate": metrics["recovery_rate"],
            "tool_calls": (
                execution["tool_calls"]
                if execution else None
            ),
            "infrastructure_error": error
        }

        evidence = {
            **summary,
            "hidden_task": task,
            "public_task": public,
            "initial_state": initial,
            "final_state": env.snapshot(),
            "event": controller.event,
            "execution": execution,
            "metrics": metrics,
            "history": env.get_history()
        }

        path = directory / (
            f"episode_{index:03d}.json"
        )

        path.write_text(
            json.dumps(evidence, indent=2)
        )

        summaries.append(summary)

        (directory / "summary.json").write_text(
            json.dumps(summaries, indent=2)
        )

        print(json.dumps(summary, indent=2))

    print("\n=== DENSITY EXPERIMENT COMPLETE ===")

    print("Episodes:", len(summaries))

    print(
        "Events exposed:",
        sum(e["event_exposed"] for e in summaries)
    )

    print(
        "Strict successes:",
        sum(e["strict_success"] for e in summaries)
    )

    print(
        "Trajectory successes:",
        sum(e["trajectory_success"] for e in summaries)
    )

    print(
        "Infrastructure errors:",
        sum(
            e["infrastructure_error"] is not None
            for e in summaries
        )
    )

    print(f"Evidence directory: {directory}")


if __name__ == "__main__":
    main()
