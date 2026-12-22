# BusVenture

A modern bus travel platform connecting passengers, bus operators and administrators.

## Current status
Phase 0 foundation is complete. Phase 1 adds GitHub-based AI automation and autonomous development workflows. The React + TypeScript screen remains a development placeholder, not a functioning booking service.

## Start development
Requirements: Node.js 22+ and npm 10+.

```sh
npm ci
npm run dev
```

## Quality checks
```sh
npm run typecheck
npm test
npm run build
```

GitHub Actions runs typecheck, tests and the production build for pull requests targeting `main`. See [AI automation](docs/AI_AUTOMATION.md) for issue triage, implementation, PR review, security scanning and Copilot setup.

## Project documents
- [Agent instructions](AGENTS.md)
- [AI team roles](AGENT_ROLES.md)
- [AI automation guide](docs/AI_AUTOMATION.md)
- [Product specification](PRODUCT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Security baseline](SECURITY.md)
- [Delivery roadmap](ROADMAP.md)
- [Development guide](docs/DEVELOPMENT.md)
- [Contribution guide](CONTRIBUTING.md)

## Cost and production policy
The project is designed around zero-cost services where feasible. Copilot Free agent usage and GitHub Actions minutes are limited and may run out; no paid upgrade or billing is authorised. Provider quotas and eligibility must be verified before use. No production data changes or production deployments are authorised by this repository setup.
