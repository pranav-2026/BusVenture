# Agent Instructions

## Mission
Build BusVenture as a reliable, accessible bus discovery, operator management and passenger booking platform. Work autonomously on development tasks within the approved scope, but never cross production or financial boundaries.

## Required workflow
1. Read `PRODUCT_SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md` and `ROADMAP.md` before making substantial changes.
2. Inspect the existing implementation before editing. Preserve working behaviour and data contracts.
3. Make the smallest coherent change that satisfies the task.
4. Add or update tests for behaviour and security boundaries.
5. Run the checks actually available in the repository. Report exact commands and results; never claim a check passed if it was not run.
6. Summarise changed files, risks, migration effects and follow-up work in the pull request.

## Autonomy boundaries
- Development branches, implementation, tests, documentation and staging-only work are permitted within configured free-tier limits.
- Do not enable billing, purchase services, subscribe to paid plans, add paid API dependencies, or create unexpected recurring costs.
- Do not access, alter, migrate, seed, reset or delete production data or production resources.
- Do not deploy to production, change production secrets, or merge a production release without explicit user approval.
- Never expose credentials, tokens, private user data or secrets in logs, commits, issues or pull requests.
- Do not merge a change when required checks are missing, failing, skipped or inconclusive. A review must be substantive and independent of the implementation where possible.
- Do not create additional repositories or unrelated branches. Use the task branch provided by the maintainer.

## Engineering standards
- Prefer TypeScript, strict typing, small modules and explicit validation at trust boundaries.
- Validate all user-controlled input on the server. Enforce authorization server-side.
- Use parameterized database operations; never concatenate untrusted input into SQL.
- Keep secrets in provider secret stores, never in source control or client bundles.
- Treat payment callbacks and uploaded files as untrusted.
- Use migrations for schema changes. Never silently discard or rewrite existing booking/seat data.
- Make interfaces responsive, keyboard accessible and usable on low-powered mobile devices.
- Avoid unnecessary dependencies and document why a new dependency is needed.

## Reporting
State what changed, what was tested, what remains unverified, and whether any external service or account action is required. Be explicit about free-tier constraints.
