# Repeated Run Execution Design

## Identity

Repeat execution IDs use `BASE_EXECUTION_ID-R001`, `R002`, and higher. Repeat index starts at 1.

## Run semantics

- reuse the same frozen inputs;
- preserve each repetition separately;
- never overwrite successful execution records;
- do not count repeats as independent candidates;
- aggregate repeated outputs only with repeat clustering documented;
- preserve retry history without duplicating successful executions.

## Current implementation

The module provides repeat ID generation, repeat-count validation and duplicate-success prevention. Live provider execution remains unauthorized and is not initiated.
