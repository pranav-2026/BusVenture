# BusVenture OpenRouter Autonomous Coding Agent

## Operating mode

The coding agent is the development engine. It runs in a fresh GitHub-hosted Actions runner, reads the checked-out repository, selects one bounded task from the existing Stage 6–12 roadmap, edits permitted source/tests/docs files, runs compilation and the full pytest suite, inspects its patch, pushes a dedicated `ai/weekly-*` branch, and opens a pull request.

**The agent cannot merge pull requests or deploy the application.** The owner alone reviews and merges. It is deliberately not triggered by pull-request events and never uses `pull_request_target`.

## Schedule and manual run

- Scheduled: Sundays at 03:30 UTC (09:00 IST).
- Manual: Actions → BusVenture Autonomous Development → Run workflow.
- A run exits before calling OpenRouter whenever any pull request is already open. This avoids stacking changes on top of unresolved work.
- A run also exits without a PR if OpenRouter is unavailable, the model cannot complete a task, tests fail, the patch is too large, a protected path is touched, or a secret-like string is detected.

## Zero-cost model policy

Model route: `openrouter/free`, which selects an available free model. No paid model is configured as a fallback. OpenRouter free endpoints are rate-limited and may be unavailable; a run stops rather than switching to a paid model. Current limits and model availability can change. Check OpenRouter's free-model page before relying on a particular model. The selected free model must support tool/function calling; if it does not, the run stops without creating a PR.

## Permissions and safety

The workflow grants only:
- `contents: write` — push the agent's new branch.
- `pull-requests: write` — open a PR.

It does not grant Actions administration, deployments, packages, issues, or environment access. Checkout does not persist the GitHub token in repository Git configuration. The token is supplied only to the agent process for Git push and the GitHub PR API. Test subprocesses have GitHub and model credentials removed.

The agent's model tools are restricted to:
- list tracked project source, tests and docs;
- read tracked UTF-8 files (not environment files, databases, instance data or `.git`);
- write files only under `app/`, `tests/` and `docs/`;
- run Python compilation and the full pytest suite;
- inspect the diff;
- finish a task after a passing test run.

It cannot modify workflows, scripts, dependencies, configuration, migrations, secrets or deployment files. Patch limits: 12 files and 800 changed lines. No new dependencies. No real payments, refunds, messaging, GPS hardware, production data, deployment or external account actions.

The runner is ephemeral. The agent does not have access to the owner's laptop or local files.

## Required setup

1. In GitHub → Settings → Secrets and variables → Actions, create `OPENROUTER_API_KEY`.
2. Use an OpenRouter key with no purchased credits / no enabled auto top-up. Do not add billing details for this workflow. The workflow calls only free model IDs.
3. Keep the repository's default `GITHUB_TOKEN` permissions at the narrowest setting. The workflow declares the exact job permissions needed for branch pushes and PR creation.
4. Keep branch protection/rulesets on `main`; require CI and human review. Do not enable auto-merge or bot merge permissions.
5. Manually dispatch once after this PR is merged and after existing open PRs are resolved.

If the API key is absent, the model is rate-limited, or free models are down, no code changes are pushed. There is no Gemini or paid fallback in the coding agent.

## Existing test baseline

The agent always runs the full suite before creating a PR. A failing baseline prevents PR creation unless the agent can make a focused, tested correction within its permitted scope. The current repository has an open seat-hold fix PR; the agent intentionally pauses while any PR remains open.

## Human review checklist

Before merging any agent PR:
- inspect every changed file and the full diff;
- confirm CI passed on the exact PR head;
- verify no credentials, personal data or unrelated files were added;
- check authorization, ownership, validation, CSRF and booking/payment invariants;
- reject speculative changes or unverified integration claims;
- merge manually only when satisfied.

## Known limitations

This is a small, constrained agent, not a guarantee of correct software. Model tool calls can fail; free capacity can be exhausted; tests may not cover every regression; GitHub scheduled runs are best-effort. The agent should produce at most one task/PR per run. Review is mandatory, especially for booking, seat availability, fares, account permissions and payment-related code.
