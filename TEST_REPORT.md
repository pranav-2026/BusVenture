# Stage 7 Test Report

## Checks run while preparing this ZIP
- Python source compilation: PASS (`py_compile` across all project Python files).
- Jinja template parsing: PASS (all HTML templates parsed).
- ZIP integrity: PASS (checked after archive creation).

## Runtime test suite
- `python -m pytest -q`: BLOCKED during test collection.
- Exact blocker: `ModuleNotFoundError: No module named 'flask'` while importing `tests/conftest.py`.
- Dependency installation was attempted, but the package index could not be reached because DNS/network access was unavailable.
- Therefore, no runtime pytest test is reported as passing in this environment.

## Required on Linux Mint
Activate the virtual environment, install `requirements.txt` and `requirements-dev.txt`, then run:

```bash
python -m pytest -q
```

Review any failures before using the application. The new stop-management and booking tests are included in `tests/test_core.py`.


## Stage 9 verification

See `TEST_REPORT_STAGE_9.md`. Stage 9 Python compilation and Jinja parsing passed; runtime pytest is blocked in the build environment because Flask is unavailable and package-index access failed.
