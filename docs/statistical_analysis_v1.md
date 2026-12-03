# DENSITY-008 Statistical Analysis Plan

## Primary endpoint

Full-execution success using Evaluator V2,
with successful agent termination required.

## Experimental unit

One agent execution on a fixed task instance.

## Matched comparison

Pair baseline and hybrid executions using:
- Model
- Task seed
- Invalidation density

## Planned sample

60 episodes.
30 matched architecture comparisons.
5 task seed clusters.

## Primary effect estimate

Mean paired difference in binary
full-execution success.

Report the effect in percentage points.

## Secondary analysis

- Hybrid improvement count
- Hybrid regression count
- Both-success count
- Both-failure count
- Per-model success rates
- Recovery recall
- Preserved-record interference
- Executed operational violations
- Rejected proposals
- Tool calls and token consumption

## Uncertainty

Report descriptive seed-level effects.
Report a seed-cluster bootstrap interval
using 10000 resamples and RNG seed 80808.

Interpret intervals cautiously because
only five task seed clusters are available.

## Missing observations

Retain every attempted episode.

Permit at most one retry of an
infrastructure-failed episode.

Never retry valid task failures.

Protocol violations count as unsuccessful
executions and are separately identified.

Exclude unresolved infrastructure failures
from the primary paired analysis.

Report missing pairs explicitly.

Also report first-attempt success rates.

## Stopping rule

Complete the frozen 60-condition schedule,
subject to infrastructure availability.

Do not stop early because results are favorable.

## Historical evidence

Do not pool exploratory experiments
with prospective results for confirmatory inference.

## Limitations

The sample size is pragmatic rather than
formally powered.

Task seeds share the same underlying
synthetic dependency topology.

The study does not establish general
reliability across arbitrary workflows.
