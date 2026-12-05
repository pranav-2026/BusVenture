# BusVenture — Stage 4 Hardening Report

## Changes made in this stage

1. Booking now saves the passenger names submitted at checkout. A regression test assertion was added.
2. Return-trip search now excludes departures that are already in the past.
3. The demo seed command no longer contains a fixed demo-operator password. When it creates a new demo operator, it generates a random password and prints it once. Existing demo operator credentials are not reset or disclosed.
4. Production mode refuses to start if `SECRET_KEY` is not explicitly configured. Local development gets a randomly generated secret when none is configured.
5. README and changelog notes were updated.

## Checks actually executed in this build environment

- `python -m compileall -q app run.py config.py tests` — passed.
- Python AST parse — passed for 8 Python files.
- HTML parser scan — passed for 25 templates. This is a structural scan, not full Jinja rendering.
- Fixed demo password source scan — passed.
- ZIP archive integrity — checked after packaging.

## Checks not executed

- Pytest runtime suite — not executed because Flask and its dependencies are not installed in this environment, and package installation failed due to unavailable network/DNS.
- Live browser workflows, database upgrade against an existing database, concurrency/load testing, and production security audit — not executed.

## Next local verification

On the user's Linux Mint machine, activate the project's virtual environment, install `requirements.txt` and `requirements-dev.txt`, then run:

```bash
python -m pytest -q
```

If any test fails, share the complete terminal output and the failure will be fixed against the actual local environment.
