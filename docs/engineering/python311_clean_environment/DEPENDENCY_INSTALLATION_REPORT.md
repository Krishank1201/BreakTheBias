# Dependency Installation Report

## Declared dependency sources

`pyproject.toml` is the repository's dependency declaration. No `requirements.txt`, `Pipfile`, Poetry lock, or other dependency lockfile was found.

| Declaration | Installed version |
|---|---:|
| `groq>=0.37.1` | 1.7.0 |
| `google-genai>=1.0.0` | 3.12.0 |
| `python-dotenv>=1.0.0` | 1.2.5 |
| `PyYAML>=6.0` | 6.0.5 |
| `pydantic>=2.0.0` | 2.14.4 |
| Dev: `pytest>=8.0.0` | 9.2.0 |
| Build: `setuptools>=68.0` | Resolved in pip's isolated build environment; its temporary build-environment version is not retained in the runtime venv |

The dashboard imports `experiments.baseline_runner`, which imports provider adapters, so both Groq and Google GenAI packages are required for application import/startup in this repository. They were installed; neither SDK made a request.

## Installation attempts

1. In the new Python 3.13.2 venv, `python -m pip install -e ".[dev]"` initially exited 1 during `Getting requirements to build editable`. Setuptools reported: `Multiple top-level packages discovered in a flat-layout: ['data', 'configs', 'results', 'schemas', 'dashboard', 'providers', 'evaluation', 'experiments']`. Dependency resolution had not begun.
2. `pyproject.toml` was updated with explicit namespace package discovery for `dashboard*`, `evaluation*`, `experiments*`, and `providers*`.
3. The same declared install command then completed with exit 0, building and installing the editable project and all declared runtime/dev dependencies. No version pins were invented and no dependency was omitted.

The generated editable-install `break_the_bias.egg-info/` directory was added to `.gitignore` with the standard `*.egg-info/` pattern.

## Environment and package integrity

- Python: 3.13.2, 64-bit Windows 11 / AMD64.
- Venv pip: 24.3.1.
- `pip check`: `No broken requirements found.` (exit 0).
- `pip show break-the-bias`: version 0.1.0; editable project location points to the current local repository.
- A general `importlib.metadata` scan while the repository root was on `sys.path` also saw source-tree `break_the_bias.egg-info` alongside the venv `.dist-info`. This is the expected editable-install metadata pair, not two installed copies: `pip show` and a site-packages-only scan each found one installed distribution.
- Imported `dashboard.app`, `experiments.pm_runner`, `providers.groq_provider`, `providers.gemini_provider`, `groq`, `google.genai`, `dotenv`, `yaml`, `pydantic`, and `pytest`.
- `sys.prefix` is the clean venv, `site.ENABLE_USER_SITE=False`, and no global site-packages are used.
- Provider API key environment-variable names were absent from the process environment; `.env` was absent. Values were not printed or read for this check.

## TLS/proxy/certificate configuration

For the successful install, pip used its normal verified TLS configuration. `pip config list` returned no entries. Proxy variables and custom CA/certificate variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `PIP_CERT`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`, `SSL_CERT_FILE`) were unset. No TLS verification bypass was used. The PyPI TLS error reported by the prior handoff was not reproduced. Its verbatim exception text was not retained in the available run record, so it cannot be quoted accurately here.

`providers/config.py` loads `.env` on demand. The actual configured provider credential variables are `GROQ_API_KEY` and `GEMINI_API_KEY`; model selection uses `GROQ_MODEL` and `GEMINI_MODEL`. The `.env.example` file contains blank credential placeholders; `.env` was absent during this check.

The setup uses the project's declared dependency ranges, so future installs may resolve newer compatible versions. The observed installed package set and exact runtime results are in [PYTHON_ENVIRONMENT_MANIFEST.json](./PYTHON_ENVIRONMENT_MANIFEST.json).
