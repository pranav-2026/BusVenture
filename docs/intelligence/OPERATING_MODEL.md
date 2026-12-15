# BusVenture intelligence operating model

## Purpose
A cloud-only, free-tier-oriented R&D and controlled feature-development loop. No local development, local model/server, production database, live payment or deployment access is provided.

## Automated and manual workflows
- **CI:** read-only workflow permissions; compiles Python and runs pytest. It runs automatically on its configured push and pull-request events.
- **Weekly R&D:** manual dispatch only; gathers public feeds and submits a research-report PR. No recurring schedule is active.
- **Autonomous development:** manual dispatch only; may propose a small public read-only feature, its dedicated template/assets and additive tests. It validates on a separate secret-free runner and opens a draft PR only after tests pass. No recurring schedule is active.
- Both optional agent workflows remain available through the GitHub Actions **Run workflow** button. See [SCHEDULES.md](SCHEDULES.md).

## Controlled feature scope
Permitted: new isolated public GET-only feature blueprint, its own templates, CSS, additive tests with the `test_ai_features_*.py` name, and ordinary root-level docs. The only existing Python file it may modify is `app/__init__.py`, and only by adding two exact blueprint registration lines.

Prohibited: existing routes, models, authentication/authorization, booking, payment/refund, admin/operator mutations, existing templates/JavaScript/tests, dependencies, workflows, scripts, configuration, secrets, migrations, databases, deployment and production settings. AI-generated feature views may only render their own templates; they cannot access the database, session, user identity, external services or state-changing endpoints.

The shared validator enforces file allowlists/status, exact app registration, Python AST shape, GET-only feature views, restricted feature assets, patch size/count/line limits, UTF-8, binary/symlink rejection and common secret patterns. These controls are defense-in-depth; they do not replace code review or prove the generated feature secure.

## Three-job boundary
- **Generate:** OpenRouter free route; read-only GitHub token and no code execution.
- **Validate:** separate fresh runner with no secrets/write token; applies trusted-policy-approved patch, compiles and runs full tests.
- **Publish:** receives tested patch, revalidates, then pushes a branch and opens a draft PR. This job has contents-write and pull-requests-write permission, which is broader than a PR-only token. Main branch protection and independent human review are essential.

## Human control and cost
The owner audits every PR and alone merges. No auto-merge, deployment, production data, live payments/refunds, messaging or hardware integration. No paid model fallback, purchased credits or auto-top-up. GitHub Actions and free model availability are best-effort.
