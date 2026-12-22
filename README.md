# BusVenture

A modern bus travel platform connecting passengers, bus operators and administrators.

## Current status
The repository contains the Phase 0 foundation and a minimal React + TypeScript application shell. Product features are delivered in stages; the current screen is a development placeholder, not a functioning booking service.

## Start development
Requirements: Node.js 22+ and npm 10+.

```sh
npm install
npm run dev
```

## Quality checks
```sh
npm run typecheck
npm test
npm run build
```

GitHub Actions runs these checks for pushes to `main` and `foundation/phase-0`, and for pull requests targeting `main`.

## Project documents
- [Agent instructions](AGENTS.md)
- [Product specification](PRODUCT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Security baseline](SECURITY.md)
- [Delivery roadmap](ROADMAP.md)
- [Development guide](docs/DEVELOPMENT.md)
- [Contribution guide](CONTRIBUTING.md)

## Cost and production policy
The project is designed around zero-cost services where feasible. Provider quotas and eligibility must be verified before use. No paid billing, production data changes or production deployments are authorised by this repository setup.
