# BusVenture autonomous coding agent

## Purpose and schedule
The coding agent autonomously selects and implements one bounded improvement per run on GitHub-hosted runners. Its default schedule is Sunday at 09:00 India time (03:30 UTC), with manual dispatch available. To change the schedule, edit the single cron line in `.github/workflows/autonomous-development.yml`; see [SCHEDULES.md](SCHEDULES.md) for simple instructions and examples.

It creates one draft pull request per successful run. The owner reviews the diff, checks CI and decides whether to merge. There is no auto-merge or deployment.

## Product direction
Use public bus-booking platforms such as redBus, AbhiBus and MakeMyTrip as inspiration for professional booking flows and operator tools. Build original BusVenture interfaces, wording, assets and code. Never copy proprietary source, exact page layouts, brand assets or marketing copy. Verify competitor feature claims from dated, cited public sources before relying on them.

Prioritize complete, useful passenger/operator workflows: clear search and filters, transparent fares, responsive seat selection, boarding/drop-off clarity, booking management, accessible ticketing, trust and support information, operator fleet/trip management, and actionable admin visibility. Do not invent unavailable live integrations.

## Strict AI boundaries
The workflow has three separate jobs:

1. **Generate** — OpenRouter free model route only, GitHub read-only permissions. The model can read tracked project files for context, but its write tool permits only static CSS under app/static/css/ and ordinary docs/*.md or docs/*.txt files. It cannot push, create PRs, merge, deploy or execute tests/code. It cannot change workflows, scripts, dependencies, configuration, migrations, secrets or deployment files.
2. **Validate** — receives the patch as an untrusted artifact on a fresh runner. No model key, GitHub write token or other repository secret is passed to this job. It validates paths/size, applies the patch, installs the repository's existing test dependencies, compiles and runs the full pytest suite. Generated application code is executed only in this isolated, secret-free job.
3. **Publish** — runs only after validation succeeds. It receives the already-tested patch, independently rechecks paths, file count, line count, size and common secret patterns, applies it and opens a **draft** PR. It does not install dependencies, run tests, import or execute generated application code. It is the only job with repository contents write and pull-requests write permission.

The publishing token technically has repository write capability because it must push a branch and open a PR. GitHub's permission model does not provide this workflow with a special “push but never merge” token. The main-branch ruleset is therefore essential: require CI and human approval, dismiss stale approvals, require approval after the latest push, prevent bypass, and keep auto-merge off. The active ruleset has no bypass actors. Do not treat workflow code restrictions as a substitute for repository rules.

## Allowed changes
The AI may write only app/static/css/*.css and ordinary docs/*.md or docs/*.txt files. It cannot change application logic, templates, JavaScript, tests, workflows, scripts, dependencies, configuration, migrations, secrets, databases, deployment files, research reports or intelligence/policy documentation. The publisher independently enforces the same narrow allowlist. Explicitly protected include:
- all of app/ except app/static/css/*.css; all of tests/; .github/, scripts/, dependency manifests and lockfiles;
- app configuration/settings/extensions, instance data, uploads and migrations;
- test fixtures and shared test configuration;
- research and intelligence policy/agent documentation;
- secrets, databases, deployment and production settings.

A shared trusted validator parses unified-diff headers correctly (including /dev/null additions and deletions), rejects ambiguous/quoted paths, validates the path allowlist, checks UTF-8, size, file count, changed-line count, binary/symlink changes and a broader set of common credential patterns. Both the secret-free validation job and publisher rerun this same validator before applying the patch. Maximum 12 files, 800 changed lines and 2 MB. Binary and symlink patches are rejected. No new dependencies.

## Cost and availability
Coding uses the OpenRouter `openrouter/free` route only. It has no paid model or Gemini fallback. Weekly research also uses the configured OpenRouter free route; if it is unavailable, the research script writes a source digest without AI analysis. Do not add credits, auto top-up or paid billing for this automation. If the free route is unavailable, rate-limited or cannot use tools, coding stops without a PR. GitHub Actions usage is subject to account quotas; scheduled runs are best-effort.

## Required setup
- The workflow reads the `OPENROUTER_API_KEY` GitHub Actions repository secret. The repository owner has configured this secret; its value is not readable to the assistant and should never be pasted into chat or source files.
- In repository Actions settings, allow GitHub Actions to create pull requests.
- Keep the active main ruleset requiring CI and human approval, with no bypass actors.
- Keep auto-merge disabled.
- The coding agent pauses when an open non-research code PR exists; resolve that PR before expecting a scheduled coding run.

No local development, local model, local server, production database, live payment, real refund, GPS hardware, messaging integration, deployment or hosting setup is part of this agent.

## Human audit checklist
For each AI draft PR, review every changed file, inspect the complete diff, confirm CI on the exact head SHA, and verify authorization/ownership, CSRF, validation, seat availability, fare calculations and booking/payment invariants. Reject unsupported competitor claims and unverified external integrations. Merge manually only when satisfied.

This agent is not a correctness guarantee. Free model availability, GitHub schedules and CI are best-effort. A green test suite does not replace security and product review.
