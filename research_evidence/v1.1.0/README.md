# DependencyBench — Research Evidence v1.1.0

## Publication

DependencyBench: A Diagnostic Protocol for Operational
Reliability in Autonomous LLM Agents

Author: Rahul Singh
Date: December 2026

## Research scope

This release presents a controlled diagnostic protocol
for selective dependency recovery following changes
to persistent state.

It is not intended as a comprehensive benchmark of
autonomous agent capabilities.

## Public analytical datasets

| File | Description |
|---|---|
| historical_severity.json | 60 prospective executions with retrospective severity analysis |
| exploratory_pilot.json | Eight exploratory LLM attempts |
| schema_diagnostic.json | Nine isolated tool-schema diagnostic probes |
| evidence_integrity.json | SHA-256 hashes of 101 frozen evidence files |

## Principal results

| Metric | Baseline | Hybrid |
|---|---:|---:|
| Strict full-execution success | 15/30 | 30/30 |
| No-op-tolerant success | 27/30 | 30/30 |

The relaxed comparison does not establish a nonzero
effect. The observed improvement depends substantially
on the evaluation contract.

## Violation severity

The baseline executions contained 182 unique executed
write violations:

- 176 redundant correct-value rewrites.
- 5 stale-value rewrites.
- 1 incorrect value-changing write.

## Experimental limitations

- One flat dependency topology in the primary study.
- Ten task instances and five task seeds.
- One trajectory per experimental condition.
- No guard-only or verifier-only ablation.
- Shared deterministic rule oracle.
- Exploratory pilot restricted to one matched seed.
- Locally recorded prospective protocol.
- Author-side computational audit, not independent
  replication or external peer review.

## Data availability

The public datasets contain selected analytical metrics.
Native provider responses and full raw execution traces
are excluded pending redistribution review.

The original frozen evidence remains preserved in the
private research archive.

The supplied original evidence hashes document provenance
but cannot independently verify files that are not public.

## Reproducibility

The public analytical datasets support recalculation
of the principal reported numerical findings.

The evaluation implementation and regression tests
are included in the repository.

Full raw-trace verification and exact experimental
replication require additional artifacts and access
to the tested model configurations.

Run the offline regression suite using:

    python -m pytest tests/ research_extensions/ -v

## License

Evaluation source code is distributed under Apache 2.0.
This does not grant redistribution rights to restricted
third-party provider responses.

## Citation

Please cite the accompanying research manuscript.
An archival DOI will be added after the Zenodo deposit.
