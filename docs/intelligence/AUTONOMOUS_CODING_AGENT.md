# BusVenture autonomous coding agent

## Purpose and schedule
The coding agent autonomously selects and implements one bounded improvement per run. It runs on GitHub-hosted runners every Sunday at 09:00 India time (03:30 UTC), with manual dispatch available. It reads the roadmap, current application code, tests, latest research digest and the product benchmark guide.

It creates one draft pull request per successful run. The owner reviews the diff, checks CI and decides whether to merge. There is no auto-merge or deployment.

## Product direction
Use public bus-booking platforms such as redBus, AbhiBus and MakeMyTrip as inspiration for professional booking flows and operator tools. Build original BusVenture interfaces, wording, assets and code. Never copy proprietary source, exact page layouts, brand assets or marketing copy. Verify competitor feature claims from dated, cited public sources before relying on them.

Prioritize complete, useful passenger/operator workflows: clear search and filters, transparent fares, responsive seat selection, boarding/drop-off clarity, booking management, accessible ticketing, trust and support information, operator fleet/trip management, and actionable admin visibility. Do not invent unavailable live integrations.

## Strict AI boundaries
The workflow has three separate jobs:

1. **Generate** — OpenRouter free model only, GitHub read-only permissions. The model can read tracked project source/tests/docs and write a limited patch in its temporary workspace. It cannot push, create PRs, merge, deploy or execute tests/code. It cannot change workflows, scripts, dependencies, configuration, migrations, secrets or deployment files.
2. **Validate** — receives the patch as an untrusted artifact on a fresh runner. No model key, GitHub write token or other secret is present. It validates paths/size, applies the patch, installs the repository's existing test dependencies, compiles and runs the full pytest suite. Generated code is executed only in this isolated, secret-free job.
3. **Publish** — runs only after validation succeeds. It receives the already-tested patch, rechecks paths and secret patterns, applies it and opens a **draft** PR. It does not install dependencies, run tests, import or execute generated code. It is the only job with contents write and pull-requests write.

The publishing token technically has repository write capability because it must push a branch and open a PR. GitHub's permission model does not give this workflow a special “push but never merge” token. Therefore the hard human-only merge boundary must also be enforced in repository settings: protect main with required human approval and successful CI, disable bypass for GitHub Actions/bots, and keep auto-merge off. Never treat application-level code restrictions as a substitute for repository rules.

## Allowed changes
The AI may propose changes only under app/, tests/ and docs/, and only text source/documentation extensions. Explicitly protected include:
- .github/, scripts/, dependency manifests and lockfiles;
- app configuration/settings/extensions, instance data, uploads and migrations;
- test fixtures and shared test configuration;
- research and intelligence policy/agent documentation;
- secrets, databases, deployment and production settings.

The workflow repeats path/size checks independently of the model's own tool policy. Maximum 12 files and 800 changed lines. No new dependencies.

## Cost and availability
The coding model route is openrouter/free only. No paid model or Gemini fallback exists for coding. Do not add credits, auto top-up or paid billing for this automation. If a free model is unavailable, rate-limited, or cannot use tools, the run stops without a PR. GitHub Actions usage is subject to current account quotas; scheduled runs are best-effort.

## Required setup before activation
- Add OPENROUTER_API_KEY as a GitHub Actions secret. Use a no-credit/no-auto-top-up key arrangement; do not add paid billing.
- Ensure repository Actions allow workflows to create pull requests.
- Set main branch rules to require CI and at least one human approval, dismiss stale approvals, require approval after the latest push, and disallow bypass by admins/bots where GitHub offers that setting.
- Keep auto-merge disabled.
- Resolve existing open code PRs before expecting a scheduled coding run to proceed.

No local development, local model, local server, production database, live payment, real refund, GPS hardware, messaging integration, deployment or hosting setup is part of this agent.

## Human audit checklist
For each draft PR, review every changed file, inspect the complete diff, confirm CI on the exact head SHA, and verify authorization/ownership, CSRF, validation, seat availability, fare calculations and booking/payment invariants. Reject unsupported competitor claims and unverified external integrations. Merge manually only when satisfied.

This agent is not a correctness guarantee. Free model availability, GitHub schedules and CI are best-effort. A green test suite does not replace security and product review.
