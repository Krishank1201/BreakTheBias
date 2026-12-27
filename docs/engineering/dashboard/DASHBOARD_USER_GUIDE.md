# Dashboard User Guide

## Start

```powershell
python dashboard/app.py --mode research --repo-root . --port 8501
```

Open `http://127.0.0.1:8501`.

## Filtering

Use candidate, condition, execution-status and search controls. Search by execution ID or review case ID.

## Interpretation

- Green status does not establish research validity.
- Human H1/H2/H3 are same-person passes.
- AI reviews are advisory.
- Quarantine records remain excluded until an authorized disposition.
- Phase 5, Phase 6 and Phase 7 statuses are displayed but not changed.
