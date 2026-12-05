# BusVenture Intelligence — Phase A operating model

## Purpose

Provide a low-maintenance, cloud-run R&D loop around the existing Stage 9 Flask application. This layer is separate from the passenger/operator/admin application and does not modify its runtime behavior or database.

## Current automation

1. **CI (`.github/workflows/ci.yml`)** runs on pushes, pull requests to `main`, and manual dispatch. It installs the existing development requirements, compiles Python, and runs pytest on GitHub-hosted Ubuntu/Python 3.11.
2. **Weekly R&D (`.github/workflows/weekly-research.yml`)** runs Sundays at 02:30 UTC or manually. It reads public RSS/Atom feeds, sends a bounded digest to OpenRouter, falls back to Gemini if OpenRouter fails, and writes a dated Markdown report under `docs/research/`.
3. If neither API secret exists or both providers fail, the workflow writes a source digest rather than failing or spending money.

## Autonomy boundary

Autonomous: source collection, research synthesis, report generation, and committing reports to the repository.

Not autonomous in Phase A: editing Flask code, changing dependencies, changing database schema, opening/merging code PRs, deploying the application, handling payments, or accessing passenger/operator records. Candidate work is reported for later implementation. This boundary protects existing Stage 1–9 behavior while the baseline tests are first run in cloud CI.

## Secrets

Add repository Actions secrets:

- `OPENROUTER_API_KEY` — primary provider.
- `GEMINI_API_KEY` — optional fallback provider.

Both are optional at runtime. The workflow never prints keys. Keep model IDs configurable through workflow environment variables. OpenRouter free model availability and quotas can change; Gemini free-tier availability and data terms can change. No paid fallback is configured. Do not put personal, passenger, operator, credential, or payment data in prompts.

## Zero-cost safeguards

- No paid API fallback, billing setup, cloud database, or hosting is provisioned by this phase.
- GitHub Actions usage is subject to the account/repository's current free quota and fair-use limits. A public repository generally receives free standard GitHub-hosted runner usage, but confirm current GitHub terms.
- Scheduled GitHub workflows can be delayed or disabled by GitHub; they are best-effort, not a guaranteed always-on service.
- The report workflow uses public feeds only and has network timeouts and item/response size limits.
- `GITHUB_TOKEN` is scoped to repository contents write only for the research workflow; CI is read-only.
- Protect `main` with required CI checks before accepting code changes. Do not enable unrestricted bot merge.

## Phase A acceptance checklist

- [ ] Create a public GitHub repository and upload the unchanged Stage 9 source plus this intelligence layer.
- [ ] Confirm `BusVenture CI` passes on GitHub. Existing Stage 9 report says runtime tests were not previously run; this cloud run is the first baseline verification.
- [ ] Add the two optional API secrets in Settings → Secrets and variables → Actions.
- [ ] Run `BusVenture Weekly R&D` manually once; verify a report is committed to `docs/research/`.
- [ ] Confirm report workflow cannot change `app/`, `tests/`, requirements, database or deployment files.
- [ ] Enable branch protection / ruleset requiring CI before merging changes to `main`.

## Phase B — Autonomous coding (review required)

The OpenRouter coding agent is defined in `scripts/coding_agent.py`, scheduled by `.github/workflows/autonomous-development.yml`, and documented in `docs/intelligence/AUTONOMOUS_CODING_AGENT.md`.

- Selects one bounded Stage 6–12 task per run.
- Edits only `app/`, `tests/` and `docs/`; no workflow, script, dependency, configuration, migration, secret or deployment edits.
- Runs compilation and the full pytest suite; stops if it cannot produce a passing, bounded patch.
- Pushes a separate `ai/weekly-*` branch and opens a pull request.
- Pauses if any pull request is already open.
- Uses OpenRouter free-model routing only. There is no paid or Gemini fallback for coding.
- Has no merge or deployment capability. The owner reviews and merges every PR manually.

This is a bounded code-writing agent, not a guarantee of correctness. Require CI and human review; do not enable auto-merge. The coding workflow needs the `OPENROUTER_API_KEY` Actions secret and the workflow-scoped `GITHUB_TOKEN` permissions. Free model capacity and GitHub Actions usage remain subject to changing provider limits.

Do not connect runtime hosting or production integrations in this phase. The existing demo application remains non-production until its security, migration, backup, concurrency and deployment checks are completed.
