# DependencyBench

### Beyond Final-State Accuracy in Autonomous LLM Agents

A research benchmark for evaluating selective
dependency recovery and operational reliability
under dynamic state changes.

## Overview

Autonomous agents can achieve the correct final
state while performing unnecessary modifications,
incorrect intermediate actions, or premature
completion.

DependencyBench evaluates not only whether an
agent reaches the correct outcome, but whether
its execution respects operational constraints.

## Key Research Findings

A prospective experiment across three model
families, five task seeds, two invalidation
densities, and two execution architectures
produced the following results:

| Metric | Baseline | Hybrid |
|---|---:|---:|
| Full-execution success | 50% | 100% |
| Final-state correctness | 90% | 100% |
| Mean recovery recall | 93.33% | 100% |
| Mean overreach | 34.78% | 0% |
| Unnecessary writes | 177 | 0 |
| Incorrect writes | 6 | 0 |
| Mean input tokens | 432,684 | 468,445 |

The hybrid architecture improved full-execution
success by 50 percentage points across 30 matched
comparisons.

95% seed-cluster bootstrap interval:
30 to 66.7 percentage points.

## Model-Level Results

| Model | Baseline | Hybrid |
|---|---:|---:|
| GPT-4.1-mini | 30% | 100% |
| Claude Haiku 4.5 | 100% | 100% |
| Gemini 3.5 Flash-Lite | 20% | 100% |

Each model-architecture combination contains
10 evaluable prospective episodes.

These results describe performance on the tested
workflows and do not establish universal reliability.

## Benchmark Capabilities

- Controlled dependency invalidation
- Dynamic environmental perturbations
- Selective state recovery
- Preservation of unaffected records
- Execution-trajectory evaluation
- Transient corruption detection
- Deterministic write enforcement
- Completion verification
- Cross-provider agent evaluation
- Symbolic reference execution

## Repository Structure

    agents/             Agent architectures
    benchmark/          Task generators
    environments/       Stateful environments
    evaluators/         Evaluation implementations
    experiments/        Experimental runners
    tests/              Regression tests
    docs/               Experimental protocols
    research_evidence/  Prospective results
    release_metadata/   Reproducibility metadata

## Installation

Python 3.13 was used in the research environment.

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r release_metadata/requirements_snapshot.txt

The dependency snapshot was captured after
experimental execution and represents the
current release environment.

## Run Tests

    python -m pytest -q

The final local regression run passed 171 tests.

## Offline Symbolic Validation

No LLM API credentials are required for this
symbolic experiment after dependencies are installed.

    python -m experiments.density_008 \
        --agent symbolic \
        --architecture hybrid \
        --seeds 78824 29119 77867 26607 27129 \
        --densities 25 50

## Verify Implementation Integrity

    python -c 'from experiments.campaign_008 import verify_integrity; verify_integrity()'

## Research Evidence

The prospective analysis is available in:

    research_evidence/confirmatory_results.json

Raw execution traces are retained separately.
Their public distribution remains subject to
security and data review.

## Limitations

- Five prospective task-seed clusters.
- Controlled synthetic dependency topology.
- Explicit deterministic business rules.
- Additional computational assistance in the
  hybrid architecture.
- Limited generalization to open-ended workflows.
- Provider-dependent execution behavior.

The benchmark evaluates system-level operational
reliability rather than universal model intelligence.

## Research Paper

DependencyBench: Beyond Final-State Accuracy
in Autonomous LLM Agents

Preprint and permanent artifact links will be
added following publication.

## Citation

Academic citation metadata is available in
CITATION.cff.

## License

The original DependencyBench source code is licensed
under the Apache License, Version 2.0.

See LICENSE and NOTICE for details.

Third-party materials and raw provider responses
are subject to their respective terms.
