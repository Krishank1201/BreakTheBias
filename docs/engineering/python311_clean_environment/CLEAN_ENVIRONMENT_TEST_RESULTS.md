# Clean Environment Test Results

All commands below used the new Python 3.13.2 virtual environment at `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228`. Tests were run without live provider requests.

## Environment and import checks

| Command/check | Result |
|---|---|
| `python -m pip check` | `No broken requirements found.`; exit 0 |
| Import dashboard, PM runner, both provider modules, Groq, Google GenAI, dotenv, PyYAML, Pydantic, pytest | Passed |
| `sys.prefix != sys.base_prefix` | True |
| `site.ENABLE_USER_SITE` | False |
| Global site-packages on import path | False |
| `python -m compileall -q dashboard experiments providers tests` | Exit 0 |

## Focused tests

Command:

```powershell
python -m pytest -q tests/test_reproducibility.py tests/test_live_execution_authorization.py tests/test_dashboard.py tests/test_pm_assets.py tests/test_pm_pipeline.py tests/test_round_01_pipeline.py tests/test_providers.py tests/test_stress_testing.py tests/test_cross_model.py tests/test_orchestration.py
```

Result: **120 passed, 1 skipped**, exit 0.

Explicit dashboard and authorization rerun:

```powershell
python -m pytest -q tests/test_dashboard.py tests/test_live_execution_authorization.py
```

Result: **40 passed**, exit 0.

## Full suite

The suite ran in isolated copies of the repository so validator tests could not alter original research artifacts.

| Run | Result |
|---|---|
| First Python 3.13 full run | 235 passed, 2 failed, 1 skipped. Failures: the known Phase 5 closure/Reviewer 4 source-hash mismatch and `RubricClarificationExperimentTests.test_manifest_hashes_and_determinism` raising Windows `WinError 127` inside `shutil.copy2`/`CopyFile2`. |
| Targeted rerun of the `shutil.copy2` test | 1 passed. |
| Fresh-copy Python 3.13 full rerun | **236 passed, 1 failed, 1 skipped**, exit 1. Only remaining failure: `Phase5ClosurePackageTests.test_source_artifacts_unchanged`, because the current Reviewer 4 manifest hash/size differs from the closure pin. |

The first-run `CopyFile2` exception did not recur in the standalone or fresh full rerun. It remains recorded as an intermittent Windows/Python test-fixture issue, not silently reclassified as a pass. The persistent failure is historical integrity, not a clean-environment import, dashboard, or authorization regression.

## Governance validators

Validators ran with `Path.write_text` outputs under protected roots suppressed. A before/after SHA-256 snapshot of **297** files under protected research/data/result roots was identical. These roots covered Batch 1 and other protected results, candidate data, reviewer packages/submissions, quarantine records, and Phase 5 closure material. The full suite ran in isolated copies rather than the original worktree.

| Validator | Result |
|---|---|
| Research governance audit | PASS; `execution_authorized=false` |
| Quarantine forensic package | PASS with human disposition pending; 101 issues, 34 executions, eligible overlap 0 |
| Quarantine adjudication | PASS preparation-only; 0 human decisions or eligibility changes |
| Quarantine adjudication packets | PASS; 101 issues, 34 quarantined executions, eligible overlap 0 |
| Phase 6 preparation | Exit 0; `PREPARATION_ONLY` |
| Reviewer 4 package | FAIL; current `experiments/pm_runner.py` hash/size mismatch |
| Reviewer 3 package | FAIL; current `experiments/pm_runner.py` hash/size mismatch |
| Phase 5 closure package | FAIL; current Reviewer 4 manifest hash/size mismatch |
| C08 reference mapping | FAIL; current `experiments/pm_runner.py` hash mismatch |
| Phase 7 readiness | Exit 2, blocked as expected; missing approved Phase 5 forensic source and Phase 6 human ground truth |

No manifest was regenerated or altered. The current Reviewer 4 and closure manifest contents remain unchanged by this work. Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 is unauthorized; `execution_authorized=false`.
