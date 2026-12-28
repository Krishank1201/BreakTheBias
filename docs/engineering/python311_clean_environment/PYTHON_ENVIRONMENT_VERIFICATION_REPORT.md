# Python 3.11+ Clean Environment Verification

## Verdict

**`CLEAN_ENVIRONMENT_VERIFIED_WITH_LIMITATIONS`**

A new isolated Python 3.13.2 environment installed the declared project and dev dependencies, passed `pip check`, resolved the dashboard and provider imports, compiled the application, ran focused tests, and served the dashboard in a fresh browser session. The full suite still has one known historical manifest failure. A first full run also encountered a transient Windows `shutil.copy2`/`CopyFile2` test-fixture error; the individual test and fresh full-suite rerun passed that case.

## Interpreter and isolation

- OS: Windows 11, build `10.0.26300`, AMD64, 64-bit.
- Selected supported interpreter: Python `3.13.2`.
- Interpreters found: Python `3.13.2` and `3.10.11`; Python 3.11 was unavailable.
- Base executable: `C:\Users\HPCS\AppData\Local\Programs\Python\Python313\python.exe`.
- New environment: `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228`.
- Environment executable: `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe`.
- pip: `24.3.1`.
- `sys.prefix` points to the new environment; `sys.base_prefix` points to Python 3.13's base installation.
- `site.ENABLE_USER_SITE` is `False`; `pyvenv.cfg` has `include-system-site-packages = false`; no global site-packages were found in the environment import path.
- Python 3.10.11 was not used for this verification.

The virtual environment was placed under `%TEMP%` to avoid creating an untracked environment inside the repository. Neither existing Python installation nor existing virtual environment was modified.

## Packaging issue found and fixed

The first `pip install -e ".[dev]"` attempt failed during editable metadata generation. Setuptools rejected automatic flat-layout discovery because it detected `data`, `configs`, `results`, `schemas`, and application directories as multiple top-level packages. No dependencies were installed by that failed attempt.

`pyproject.toml` now explicitly discovers the intended `dashboard*`, `evaluation*`, `experiments*`, and `providers*` namespaces. The next install completed successfully with the project's declared dependencies. `.gitignore` now ignores the generated `*.egg-info/` build metadata. No dependency versions or historical artifacts were changed.

## Verification summary

- Declared install `python -m pip install -e ".[dev]"`: exit 0.
- Required provider and dashboard imports: passed; no client was constructed and no network call was made.
- `python -m pip check`: `No broken requirements found.`; exit 0.
- `python -m compileall -q dashboard experiments providers tests`: exit 0.
- Focused subsystem suite: 120 passed, 1 skipped; exit 0.
- Dashboard and authorization suite: 40 passed; exit 0.
- Full suite on a fresh isolated source copy: 236 passed, 1 failed, 1 skipped. The remaining failure is the existing Reviewer 4/Phase 5 closure manifest mismatch.
- Fresh Python 3.13.2 dashboard: HTTP 200; browser tests verified all eight sections, six synthetic candidate profiles, 24 evidence rows, working filters and empty state, no console/HTTP/external-request errors, and no horizontal overflow at 375px. Server shutdown and closed port were verified.
- Governance: 5 validators passed, 4 historical source-hash validators failed, and Phase 7 readiness was blocked as expected. A before/after SHA-256 snapshot of 297 protected files was unchanged.

Exact commands, package versions, failures, and worktree state are recorded in [PYTHON_ENVIRONMENT_MANIFEST.json](./PYTHON_ENVIRONMENT_MANIFEST.json). See [CLEAN_ENVIRONMENT_TEST_RESULTS.md](./CLEAN_ENVIRONMENT_TEST_RESULTS.md) and [DASHBOARD_STARTUP_VERIFICATION.md](./DASHBOARD_STARTUP_VERIFICATION.md).

## TLS and network diagnosis

For the successful install, `pip config list` was empty. `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `PIP_CERT`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`, and `SSL_CERT_FILE` were unset. TLS verification remained enabled; no insecure flags or package substitutions were used. The prior PyPI TLS failure reported in the handoff was not reproduced. Its verbatim exception text was not retained in the available run record, so it cannot be quoted accurately here. The initial failure in this task was a setuptools package-discovery error, not a TLS error.

Provider configuration is loaded on demand from `.env` and `configs/baseline_model.yaml`; the configured credential variables are `GROQ_API_KEY` and `GEMINI_API_KEY`, with `GROQ_MODEL` and `GEMINI_MODEL` for model selection. No `.env` file or provider credentials were present in the verification environment.

## Remaining limitations

- Python 3.11 itself was not installed; Python 3.13.2 satisfies the declared `>=3.11` requirement and was tested instead.
- Dependencies are lower-bounded but not locked. The installed versions are an observed resolution, not a durable lockfile.
- The full suite's historical hash failure remains; do not repair the Reviewer 4 or closure manifests without artifact-custodian approval.
- One first-run Python 3.13 Windows test failed inside `shutil.copy2` with `WinError 127`; that test passed alone and in the fresh full-suite rerun. Treat it as an intermittent runner/OS fixture issue, not as a passed first run.
- Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 remains unauthorized; `execution_authorized=false`.
