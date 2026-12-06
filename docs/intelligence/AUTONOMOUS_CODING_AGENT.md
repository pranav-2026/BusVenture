# BusVenture autonomous feature developer

## Purpose and schedule
The cloud-hosted OpenRouter free-route agent selects one small, useful BusVenture improvement per run. It creates a draft pull request only after a separate secret-free validation job passes. Default schedule: Sunday 09:00 India time (03:30 UTC); manual dispatch is available. See [SCHEDULES.md](SCHEDULES.md).

## What it can build
The agent can propose:
- Public, read-only information and discovery pages in a dedicated feature blueprint
- New feature-specific HTML templates and JavaScript
- Static CSS refinements
- Additive feature tests and ordinary root-level documentation

This is deliberately a limited first step toward real feature development. The AI-created Python module is constrained to Flask Blueprint and render_template imports, GET-only routes, and rendering its own feature templates. It cannot query or change the database, access user sessions, perform authentication/authorization, or integrate with booking/payment/refund/admin/operator mutations. New feature files cannot overwrite existing files. Existing application routes and business logic are not editable by the agent.

## Protected owner-controlled areas
The agent cannot modify:
- Existing application routes, models, extensions, auth, booking, payment, refund, admin or operator logic
- Existing authentication, booking, ticket, payment or admin templates
- Existing JavaScript and existing tests; it can only add tests named `tests/test_ai_features_*.py`
- Dependencies, workflows, scripts, configuration, environment files, secrets, migrations, databases, production settings, deployment and hosting
- Research reports and intelligence/policy documentation

The only permitted edit to `app/__init__.py` is the exact additive import and registration for the isolated public feature blueprint. The trusted patch validator checks this exact diff. It also checks new feature module syntax/AST, rejects unsafe route patterns, and blocks network/storage access in feature JavaScript and active embedded form content in feature templates. These checks reduce risk but are not a proof of security; human review remains mandatory.

## Three-job security model
1. **Generate:** OpenRouter `openrouter/free` only. GitHub read-only permissions; no shell or execution tool. The model key is available only here.
2. **Validate:** fresh runner, no secrets and no write token. Applies the patch only after the shared trusted policy accepts it, installs existing dev requirements, compiles Python and runs the full pytest suite.
3. **Publish:** only after validation. Re-runs the same trusted policy, stages only approved paths and creates a draft PR. It does not execute generated application code.

The publisher token needs repository contents-write and pull-requests-write permission to push a branch and open a PR. These permissions are broader than a PR-only capability; the active main ruleset and independent human review remain essential. Never enable auto-merge or deployment.

## Limits and owner review
Maximum 12 changed files, 800 changed lines and 2 MB. Binary/symlink, unsafe paths, unsupported changes and common secret patterns are rejected. Secret scanning is defense-in-depth, not exhaustive. CI passing does not prove feature security or external provider behavior.

Review the complete diff, test changes and exact-head CI. The owner alone decides whether to merge. No merge, deployment, production database, live payment/refund, messaging, GPS hardware, paid API or billing access is granted to the agent.

## Free-tier behavior
Coding uses only OpenRouter's free route, with no paid fallback or auto-top-up. If the free route is unavailable or rate-limited, the run stops without a PR. GitHub Actions schedules are best-effort and subject to quota.
