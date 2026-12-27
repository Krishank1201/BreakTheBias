# Dashboard Architecture

## Technology

The dashboard uses the existing Python stdlib HTTP server in `dashboard/app.py`. It requires no frontend framework or database dependency. The UI is responsive HTML/CSS/JavaScript with JSON filter endpoints.

## Components

- read-only source loaders;
- immutable metric computation;
- candidate/criterion/condition/filter API;
- source drill-down records;
- research integrity warnings;
- legacy export compatibility.

## Runtime modes

- `--mode research`: Phase 5 research dashboard.
- `--mode legacy`: existing Round 1 experiment dashboard.

The default research mode reads repository data and never writes source files.
