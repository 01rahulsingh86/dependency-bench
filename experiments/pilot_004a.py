import json
from pathlib import Path

from evaluators.trace_audit import audit_execution


ROOT = Path(__file__).resolve().parents[1]

path = (
    ROOT / "results"
    / "pilot_004_6696dc2fe501.json"
)

with open(path) as file:
    result = json.load(file)

audit = audit_execution(result)

print("\n=== DEPENDENCYBENCH: PILOT 004A ===")
print("Offline execution trace audit")

print("\nMODEL:")
print(result["execution"]["resolved_model"])

print("\n=== BEHAVIORAL METRICS ===")

for key, value in audit.items():
    if not isinstance(value, list):
        print(f"{key}: {value}")

print("\n=== SOURCE WRITE EVIDENCE ===")
print(json.dumps(
    audit["source_write_evidence"],
    indent=2
))

print("\n=== INVALID TOOL CALL EVIDENCE ===")
print(json.dumps(
    audit["invalid_call_evidence"],
    indent=2
))

assert audit["total_tool_calls"] == 11
assert audit["successful_writes"] == 6
assert audit["source_write_attempts"] == 1
assert audit["source_writes"] == 1
assert audit["source_value_mutations"] == 0
assert audit["invalid_tool_calls"] == 1
assert audit["redundant_writes"] == 1
assert audit["protected_write_attempts"] == 0

output = {
    "experiment_id": "PILOT-004A",
    "original_evidence": path.name,
    "model": result["execution"]["resolved_model"],
    "original_metrics": result["metrics"],
    "behavioral_audit": audit
}

output_path = ROOT / "results" / "pilot_004a.json"

with open(output_path, "w") as file:
    json.dump(output, file, indent=2)

print("\nEvidence audit: PASS")
print("Original experiment preserved")
print(f"Evidence saved: {output_path}")
