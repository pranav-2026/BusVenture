# Contributing to BusVenture

## Before changing code
Read `AGENTS.md`, `PRODUCT_SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md` and `ROADMAP.md`. Check current code, issues and open pull requests before starting.

## AI-assisted development
- Use the AI-ready development task issue template for bounded work.
- The implementation agent starts only when the repository owner comments `/agent implement`.
- The agent must create a pull request; it cannot push directly to `main`, approve, merge or deploy.
- AI PR review is advisory and COMMENT-only.
- Never include real passenger data, credentials, payment information or secrets in issues or pull requests.
- See [AI automation guide](docs/AI_AUTOMATION.md) for setup and workflow details.

## Change expectations
- Keep changes focused and explain the user-visible outcome.
- Add tests for new behaviour and regression cases.
- Add migrations for schema changes; explain compatibility and rollback considerations.
- Do not commit secrets, real customer data, generated credentials or local environment files.
- Avoid adding dependencies without a clear need and maintenance rationale.
- Keep accessibility, mobile responsiveness and low-bandwidth use in mind.

## Pull requests
Every pull request should include:
- Purpose and summary.
- Key files and design decisions.
- Tests run, with exact commands and outcomes.
- Security and privacy impact.
- Database migration and data-preservation impact, if any.
- Known limitations and manual verification still required.

## Cost and environments
Use only approved zero-cost resources. Do not enable billing or use paid APIs. Development and staging must use isolated credentials and test data. Production actions require explicit user approval.
