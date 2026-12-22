# BusVenture — Delivery Roadmap

## Phase 0 — Foundation
- Establish repository governance, product scope, architecture and security baseline.
- Add a maintainable workspace and baseline CI after stack compatibility is verified.
- Define environment and secret boundaries.
- Exit criteria: docs reviewed, reproducible build skeleton, CI checks that genuinely run.

## Phase 1 — Platform foundation
- Build responsive application shell and shared design system.
- Implement database schema/migrations and development environment.
- Implement authentication, account verification and role-based access.
- Add audit and operational foundations.
- Exit criteria: automated tests for identity, access boundaries and migrations.

## Phase 2 — Operator and fleet
- Operator onboarding and approval.
- Company, bus, route, stop, schedule and fare management.
- Advanced drag-and-drop seat-layout designer with geometry, validation and versioning.
- Exit criteria: operators can manage a test fleet without compromising existing bookings.

## Phase 3 — Passenger discovery and booking
- Search/filter and bus detail pages.
- Passenger seat map integrated with the operator's published layout.
- Transactional seat holds, booking creation, booking history and cancellation states.
- Exit criteria: concurrency tests prove no double booking; existing seat labels and booking references remain stable.

## Phase 4 — Payments and communication
- Payment adapter and provider test-mode integration.
- Verified webhook processing, idempotency and refund-state handling.
- Booking notifications.
- Exit criteria: end-to-end test flow; no real-money activation without explicit approval.

## Phase 5 — Admin, analytics and growth
- Admin moderation and audited controls.
- Operator dashboard and intelligent analytics.
- Referrals, offers and loyalty with abuse controls.
- Exit criteria: role-isolation, reporting correctness and anti-abuse tests.

## Phase 6 — Hardening and launch readiness
- Security, privacy, accessibility, performance and reliability audits.
- Backup/restore and incident-response exercises.
- Staging acceptance and production-readiness report.
- Production deployment only after explicit user approval.

## Change control
Priorities may be adjusted as implementation reveals dependencies, but do not remove booking integrity, security or production approval gates. Record material scope changes in pull requests and update this roadmap.
