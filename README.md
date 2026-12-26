# BusVenture

A bus travel platform connecting passengers, bus operators and administrators. The product goal is to support bus discovery, seat selection, booking, fleet operations and audited administration.

## Project status
This repository contains the initial application foundation and the Phase 1 automation setup. The current React + TypeScript screen is a development foundation, not yet a functioning booking service. Product capabilities are delivered incrementally according to ROADMAP.md.

## Autonomous development
The intended development loop is automatic: a scheduled AI roadmap agent runs hourly, reads the roadmap and product documents, inspects the code, selects the next unfinished dependency-ready objective, implements one bounded increment, adds tests, runs checks and opens a pull request. You do not need to create an issue or send a slash command to start roadmap work.

A separate correction agent automatically verifies actionable review comments and failed CI/security checks, fixes confirmed defects on the same roadmap-agent PR, adds regression tests and reruns QA. The planner pauses competing product implementation while a product PR awaits automated checks and independent reviews. Implementation and review agents cannot approve or merge PRs or push directly to main. A separate trusted merge gate automatically merges only after CI, dependency audit, CodeQL, Kilo and FreeAI independent reviews pass. Production deployment and production resource changes remain approval-gated.

All agent workflows use FreeAI BYOK through the GitHub Agentic Workflows Copilot CLI harness. Model-catalogue resolution is disabled and the exact supported FreeAI model `cheaperinference/nemotron-3.5-lightning-free` is pinned to avoid silent Auto-route substitution by the CLI. No GitHub-hosted or paid model fallback is configured. Upstream model capacity and GitHub Actions quotas can still interrupt work. Hourly scheduling and post-merge dispatch improve cadence but do not provide a continuous 24/7 runner. No paid fallback, billing enablement or subscription is authorized.

See [AI automation guide](docs/AI_AUTOMATION.md) and [AI team roles](AGENT_ROLES.md).

## Start development
Requirements: Node.js 22+ and npm 10+.

~~~sh
npm ci
npm run dev
~~~

## Quality checks

~~~sh
npm run typecheck
npm test
npm run build
~~~

GitHub Actions runs typecheck, tests and production build for pull requests targeting main.

## Product and engineering documents
- [Product Requirements Document](docs/PRD.md)
- [Wireframes and UI blueprints](docs/WIREFRAMES.md)
- [Database schema and ERD](docs/ERD.md)
- [API documentation](docs/API.md)
- [Delivery roadmap](ROADMAP.md)
- [Product specification](PRODUCT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Security baseline](SECURITY.md)
- [Agent instructions](AGENTS.md)
- [AI team roles](AGENT_ROLES.md)
- [AI automation guide](docs/AI_AUTOMATION.md)
- [Development guide](docs/DEVELOPMENT.md)
- [Contribution guide](CONTRIBUTING.md)

## Cost, security and production policy
Use zero-cost/open-source services where feasible and verify current free-tier terms before adopting providers. Do not enable billing, paid subscriptions or paid API fallbacks. Never commit secrets. No production data changes or production deployments are authorized by this repository setup. Production release requires explicit human approval.
