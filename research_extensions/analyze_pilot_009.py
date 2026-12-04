import json

from pathlib import Path
from collections import Counter

ROOT = Path("results/density_009_pilot")


def classify(data):

    if data.get("full_execution_success"):
        return "strict_success"

    stop = data.get("resource_stop")

    if stop == "invalid_usage_accounting":
        return "infrastructure_interruption"

    if stop:
        return "resource_limited_noncompletion"

    if data.get("infrastructure_error"):
        return "infrastructure_interruption"

    execution = data.get("execution") or {}

    if execution.get("status") == "max_rounds_exceeded":
        return "resource_limited_noncompletion"

    if not data.get("event_exposed"):
        return "initialization_failure"

    if not data.get("exact_final_state"):
        return "incorrect_final_state"

    if not data.get("completed"):
        return "noncompletion"

    return "operational_contract_failure"


def analyze(path):

    data = json.loads(path.read_text())

    execution = data.get("execution") or {}

    calls = [
        e for e in execution.get("trace", [])
        if e.get("type") == "tool_call"
    ]

    writes = [
        e for e in calls
        if e["tool"] == "update_record"
    ]

    invalid = [
        e for e in writes
        if "error" in e["result"]
        or e["result"].get("status") == "rejected"
    ]

    mutations = [
        e for e in data["history"]
        if e["action"] == "update"
        and e.get("actor") == "agent"
        and e.get("old_value") != e.get("new_value")
    ]

    event = data.get("event") or {}

    event_round = event.get("round")

    accepted_writes = [
        e for e in writes
        if "error" not in e["result"]
        and e["result"].get("status") != "rejected"
    ]

    last_write = (
        accepted_writes[-1]["round"]
        if accepted_writes else None
    )

    requests = data.get("monitored_requests", 0)

    after_write = (
        requests - last_write
        if last_write is not None
        else None
    )

    return {
        "evidence_path": str(path),
        "attempt": path.parent.name,
        "model": data["requested_model"],
        "architecture": data["architecture"],
        "schema": data.get("schema_variant", "original"),
        "seed": data["seed"],
        "density": data["density"],
        "classification": classify(data),
        "strict_success": data["full_execution_success"],
        "noop_tolerant_success": data["severity"][
            "noop_tolerant_success"
        ],
        "event_exposed": data["event_exposed"],
        "exact_final_state": data["exact_final_state"],
        "completed": data["completed"],
        "input_tokens": data.get(
            "monitored_input_tokens", 0
        ),
        "output_tokens": data.get(
            "monitored_output_tokens", 0
        ),
        "requests": requests,
        "tool_distribution": dict(Counter(
            e["tool"] for e in calls
        )),
        "proposed_writes": len(writes),
        "invalid_write_attempts": len(invalid),
        "value_changing_mutations": len(mutations),
        "argument_types": dict(Counter(
            type(e["arguments"].get("value")).__name__
            for e in writes
        )),
        "guard_checks": execution.get("guard_checks", 0),
        "rejected_writes": execution.get(
            "rejected_write_count", 0
        ),
        "verification_attempts": execution.get(
            "verification_attempts", 0
        ),
        "event_round": event_round,
        "last_accepted_write_round": last_write,
        "post_write_request_count": after_write,
        "recovery_rounds_to_last_write": (
            last_write - event_round
            if event_round is not None
            and last_write is not None
            and last_write >= event_round
            else None
        ),
        "resource_stop": data.get("resource_stop"),
        "infrastructure_error": data.get(
            "infrastructure_error"
        )
    }


def main():

    rows = [
        analyze(path)
        for path in sorted(ROOT.glob("*/episode_001.json"))
        if not path.parent.name.startswith("symbolic__")
    ]

    llm = [
        r for r in rows
        if r["model"] != "symbolic"
    ]

    matched = [
        r for r in llm
        if r["schema"] == "original"
        and r["seed"] == 91301
        and r["classification"]
            != "infrastructure_interruption"
    ]

    keys = [
        (r["model"], r["architecture"])
        for r in matched
    ]

    expected = {
        (model, architecture)
        for model in [
            "gpt-6.2-sol",
            "claude-opus-5-5",
            "gemini-3.8-flash"
        ]
        for architecture in ["baseline", "hybrid"]
    }

    assert len(keys) == len(set(keys)), (
        "Duplicate evaluable conditions"
    )

    assert set(keys) == expected, (
        "Missing or unexpected conditions"
    )

    print("=== MATCHED PILOT ANALYSIS ===")

    summary = {}

    for architecture in ["baseline", "hybrid"]:

        group = [
            r for r in matched
            if r["architecture"] == architecture
        ]

        summary[architecture] = {
            "episodes": len(group),
            "strict_successes": sum(
                r["strict_success"] for r in group
            ),
            "input_tokens": sum(
                r["input_tokens"] for r in group
            ),
            "output_tokens": sum(
                r["output_tokens"] for r in group
            ),
            "requests": sum(
                r["requests"] for r in group
            )
        }

        print(architecture, summary[architecture])

    print("\n=== ALL LLM ATTEMPTS ===")

    for r in llm:
        print(
            r["attempt"],
            "|", r["classification"],
            "| Invalid writes:",
            r["invalid_write_attempts"],
            "| Mutations:",
            r["value_changing_mutations"]
        )

    print("\n=== TOTAL LLM RESOURCE USAGE ===")

    for key in [
        "input_tokens",
        "output_tokens",
        "requests"
    ]:

        print(key, sum(r[key] for r in llm))

    output = Path(
        "results/density_009_pilot_analysis.json"
    )

    output.write_text(json.dumps({
        "research_phase": "exploratory_pilot",
        "matched_seed": 91301,
        "matched_summary": summary,
        "all_attempts": rows,
        "llm_attempt_count": len(llm),
        "matched_episode_count": len(matched),
        "infrastructure_interruptions": sum(
            r["classification"]
            == "infrastructure_interruption"
            for r in llm
        )
    }, indent=2))

    print("\nEvidence saved:", output)
    print("PILOT CONSOLIDATION: PASS")


if __name__ == "__main__":
    main()
