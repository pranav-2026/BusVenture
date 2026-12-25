# BusVenture — Delivery Roadmap

## Phase 0 — Foundation (complete)
- Establish repository governance, product scope, architecture and security baseline.
- Add the React + TypeScript application shell and documented developer workflow.
- Pin direct dependencies and commit a generated npm lockfile.
- Add baseline GitHub Actions for typecheck, tests and production build.
- Define environment, secret, staging and production boundaries.
- Exit criteria met: foundation documents present, app builds, tests pass, lockfile committed and CI green.

## Phase 1 — AI automation and autonomous development
- Establish GitHub Agentic Workflows with a pinned compiler and generated lock files.
- Add an hourly scheduled autonomous roadmap agent that selects and implements the next unfinished objective without a user-created issue or command; use FreeAI BYOK through the Copilot CLI harness; retain issue-triggered implementation only as an optional fallback.
- Add automatic issue triage and advisory PR review, plus deterministic CI, dependency audit and CodeQL.
- Keep agent execution read-only and route GitHub writes through constrained safe outputs.
- Add dependency update proposals, dependency review and CodeQL analysis.
- Document AI credentials, usage limits, role boundaries and operational procedures.
- Exit criteria: compiler validation passes, generated workflows are committed, application CI is green, and AI workflows authenticate successfully using the existing FREEAI_API_KEY and GH_AW_GITHUB_TOKEN secrets.

## Phase 2 — Platform foundation
- Build responsive application shell and shared design system with a professional, product-specific visual language, consistent light/dark themes, accessibility and mobile-first states; use the UI/UX specialist for screen specifications and visual QA.
- Implement database schema/migrations and isolated development environment.
- Implement authentication, account verification and role-based access.
- Add audit and operational foundations.
- Exit criteria: automated tests for identity, access boundaries and migrations.

## Phase 3 — Operator and fleet
- Operator onboarding and approval.
- Company, bus, route, stop, schedule and fare management.
- Advanced drag-and-drop seat-layout designer with geometry, validation and versioning.
- Exit criteria: operators can manage a test fleet without compromising existing bookings.

## Phase 4 — Passenger discovery and booking
- Search/filter and bus detail pages.
- Passenger seat map integrated with the operator's published layout.
- Transactional seat holds, booking creation, booking history and cancellation states.
- Exit criteria: concurrency tests prove no double booking; existing seat labels and booking references remain stable.

## Phase 5 — Payments and communication
- Payment adapter and provider test-mode integration.
- Verified webhook processing, idempotency and refund-state handling.
- Booking notifications.
- Exit criteria: end-to-end test flow; no real-money activation without explicit approval.

## Phase 6 — Admin, analytics and growth
- Admin moderation and audited controls.
- Operator dashboard and intelligent analytics.
- Referrals, offers and loyalty with abuse controls.
- Exit criteria: role-isolation, reporting correctness and anti-abuse tests.

## Phase 7 — Hardening and launch readiness
- Security, privacy, accessibility, performance and reliability audits.
- Backup/restore and incident-response exercises.
- Staging acceptance and production-readiness report.
- Production deployment only after explicit user approval.

## Change control
Priorities may be adjusted as implementation reveals dependencies, but do not remove booking integrity, security or production approval gates. Record material scope changes in pull requests and update this roadmap.
