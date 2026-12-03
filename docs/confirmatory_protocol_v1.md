# DependencyBench - Prospective Replication Protocol

## Models
- gpt-4.1-mini-2025-04-14
- claude-haiku-4-5-20251001
- gemini-3.5-flash-lite

## Experimental Design
- Baseline and hybrid architectures
- Invalidation densities: 25% and 50%
- Five new task seeds
- 60 planned episodes
- Maximum 160 rounds per episode
- Randomized execution order
- Identical tasks and evaluation criteria

## Primary Endpoint
- Strict operational success

## Secondary Endpoints
- Final-state correctness
- Recovery recall
- Trajectory success
- Recovery overreach
- Transient state corruption
- Rejected writes
- Rejected completion attempts
- Token consumption

## Exclusion Policy
- Report infrastructure failures separately.
- Report protocol incompatibilities separately.
- Do not retry valid task failures.
- Report success rates across all attempts.

## Limitations
- Synthetic deterministic workflows.
- Hybrid agents receive additional computational assistance.
- Provider pacing affects latency.
- Exploratory and prospective results remain separate.

## Required Before Execution
- Independent evaluator validation.
- Finalize task seeds.
- Finalize statistical analysis.
- Verify evidence integrity.
