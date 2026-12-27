# Stress-Testing Architecture

## Purpose

The stress-testing subsystem prepares controlled perturbations of PM candidate evidence and instructions without calling a provider or creating research results.

## Modules

- `registry.py`: unique test definitions and metadata.
- `perturbations.py`: source-preserving derived inputs.
- `assertions.py`: invariant and failure assertions.
- `execution.py`: offline/no-provider adapter.
- `comparison.py`: baseline-versus-perturbed output comparison.
- `reporting.py`: deterministic result summaries.
- `orchestrator.py`: offline suite construction and reporting.
