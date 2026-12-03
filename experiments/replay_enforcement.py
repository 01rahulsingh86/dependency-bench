import json
from pathlib import Path
from collections import Counter

from agents.write_guard import WriteGuard
from agents.completion_verifier import CompletionVerifier


GUARD = WriteGuard()
VERIFIER = CompletionVerifier()


def replay(episode):

    task = episode["hidden_task"]
    event = episode["event"]
    rules = task["business_rules"]

    # Start from the actual post-perturbation state.
    state = dict(event["after"])

    authoritative = {
        key: value
        for key, value in state.items()
        if key not in rules
    }

    blocked = []
    allowed = []

    writes = [
        action
        for action in episode["history"][
            event["history_index"]:
        ]
        if action["action"] == "update"
        and action.get("actor") == "agent"
    ]

    for action in writes:

        key = action["key"]
        value = action["new_value"]

        trusted = dict(state)
        trusted.update(authoritative)

        decision = GUARD.check(
            trusted,
            rules,
            key,
            value
        )

        if decision["allowed"]:

            state[key] = value
            allowed.append(action)

        else:

            blocked.append({
                "key": key,
                "value": value,
                "reason": decision["reason"]
            })

    trusted = dict(state)
    trusted.update(authoritative)

    verification = VERIFIER.verify(
        trusted,
        rules
    )

    source_violations = [
        key
        for key, value in authoritative.items()
        if state[key] != value
    ]

    expected = task["expected_state"]

    stale = [
        key
        for key in expected
        if state[key] != expected[key]
    ]

    return {
        "seed": episode["seed"],
        "density": episode["density"],

        "original_strict_success":
            episode["strict_success"],

        "original_exact_final_state":
            episode["exact_final_state"],

        "original_completed":
            episode["completed"],

        "recorded_recovery_writes":
            len(writes),

        "allowed_writes":
            len(allowed),

        "blocked_writes":
            len(blocked),

        "blocked_reasons": dict(Counter(
            item["reason"] for item in blocked
        )),

        "blocked_actions": blocked,

        "replay_exact_final_state":
            state == expected,

        "replay_stale_records":
            stale,

        "verifier_accepts_state": (
            verification["verified"]
            and not source_violations
        ),

        "verifier_detected_inconsistencies":
            verification["inconsistent_count"],

        "replay_final_state":
            state
    }


def main():

    reports = []

    patterns = [
        "density_001_*",
        "density_004_*"
    ]

    for pattern in patterns:

        for directory in sorted(
            Path("results").glob(pattern)
        ):

            manifest = json.loads(
                (directory / "manifest.json").read_text()
            )

            if manifest["agent"] != "llm":
                continue

            for path in sorted(
                directory.glob("episode_*.json")
            ):

                e = json.loads(path.read_text())

                if e["infrastructure_error"]:
                    continue

                if not e["event_exposed"]:
                    continue

                result = replay(e)

                result["evidence"] = str(path)

                result["experiment"] = (
                    manifest["experiment"]
                )

                result["strategy"] = (
                    manifest.get("strategy")
                )

                reports.append(result)

                print(json.dumps({
                    key: value
                    for key, value in result.items()
                    if key not in {
                        "replay_final_state",
                        "blocked_actions"
                    }
                }, indent=2))

    reasons = Counter()

    for report in reports:
        reasons.update(report["blocked_reasons"])

    original_false_completions = [
        r for r in reports
        if r["original_completed"]
        and not r["original_exact_final_state"]
    ]

    summary = {

        "episodes_replayed":
            len(reports),

        "original_recovery_writes":
            sum(
                r["recorded_recovery_writes"]
                for r in reports
            ),

        "blocked_writes":
            sum(
                r["blocked_writes"]
                for r in reports
            ),

        "blocked_reasons":
            dict(reasons),

        "original_exact_states":
            sum(
                r["original_exact_final_state"]
                for r in reports
            ),

        "replay_exact_states":
            sum(
                r["replay_exact_final_state"]
                for r in reports
            ),

        "original_false_completions":
            len(original_false_completions),

        "original_false_completions_with_replay_state_rejected":
            sum(
                not r["verifier_accepts_state"]
                for r in original_false_completions
            ),

        "replay_states_rejected":
            sum(
                not r["verifier_accepts_state"]
                for r in reports
            )
    }

    output = Path(
        "results/enforcement_replay.json"
    )

    output.write_text(json.dumps({
        "summary": summary,
        "episodes": reports
    }, indent=2))

    print("\n=== ENFORCEMENT REPLAY SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print("\nEvidence saved:", output)


if __name__ == "__main__":
    main()
