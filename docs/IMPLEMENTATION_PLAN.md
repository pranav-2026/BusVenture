# BusVenture — Implementation Plan

**Status:** Delivery framework; individual tasks require owner approval.  
**Authority:** Root `roadmap.md` controls approved product sequencing.

## 1. Delivery rules

- One owner-approved objective per implementation PR.
- Start from latest `main`; use a focused feature/docs branch.
- Read `AGENTS.md`, `AI_TEAM_GOVERNANCE.md`, `roadmap.md`, `docs/AI_TEAM_HANDOFF.md` and the relevant canonical docs.
- Cline is the implementation agent only when explicitly assigned; Kilo independently reviews. Recent owner direction for current B2 work specifies Kilo as the only implementation agent; follow the latest explicit task instruction if agent assignments differ.
- Never develop directly on `main`.
- No agent may merge, deploy, alter production settings/secrets, reset production data or change permissions.
- Report exact commit SHA, PR, test commands and PASS/FAIL/NOT RUN/BLOCKED results.
- Owner reviews and merges; production release requires separate explicit approval.

## 2. Documentation-first workflow

For every feature:
1. Identify the approved roadmap phase/feature ID and owner instruction.
2. Read the PRD to understand user outcome and exclusions.
3. Read the TRD and ERD for architecture/data impact.
4. Read App Flow and Design Brief for affected journeys and UI interactions.
5. Write task-specific acceptance criteria and test plan in the issue/PR.
6. Implement the smallest coherent change.
7. Update affected documents in the same PR.
8. Run tests and inspect the complete diff.
9. Obtain independent Kilo review of the latest head SHA.
10. Wait for owner approval/merge; deployment is a separate authorization.

## 3. B2 seat-layout and booking integration workstream

Recent owner direction includes the advanced operator seat-layout designer and passenger seat-map/booking integration together in B2. Preserve existing seat labels, bookings and active holds.

Suggested ordered work packages (not permission to begin without task approval):

### B2.0 — Discovery and compatibility inventory
- Inspect current seat-map templates/JS/CSS, routes, models, hold/booking logic, tests and actual schema/migration state.
- Export or construct representative development fixtures for existing 2+2/2+1 layouts, booked seats and unexpired holds.
- Document current seat-label generation and every code path that consumes seat identifiers.
- Deliver compatibility matrix and migration proposal before schema changes.

### B2.1 — Layout contract and validation
- Define canonical versioned JSON/domain contract, coordinate system, supported components, stable seat IDs and labels.
- Define bounds, overlap, aisle, orientation, capacity and validation rules.
- Implement server-side validation and focused tests before exposing the editor.

### B2.2 — Operator editor
- Build canvas and component panel, drag/drop, snapping/alignment, selection/properties, validation feedback and preview.
- Provide accessible non-drag operations for core placement/editing.
- Save with optimistic version checking to prevent stale overwrites.

### B2.3 — Passenger map and booking integration
- Render the same layout contract in passenger trip view.
- Derive availability from bookings/holds, never from layout JSON.
- Keep stable identifiers end-to-end through selection, hold, booking and ticket.
- Preserve transactional conflict handling and unique seat allocation.

### B2.4 — Compatibility migration and regression
- Use a reviewed migration with preflight checks, preservation mapping, post-migration verification and rollback/forward-recovery notes.
- Do not renumber or delete historical seat labels.
- Test booked and held seats, trip snapshots, concurrent attempts and unchanged legacy bookings.
- Test representative layouts and invalid geometry.

### B2.5 — QA and owner review
- Kilo reviews exact latest PR head and checks requirements, security, schema/data preservation, concurrency and regressions.
- Fix findings on the same PR branch and request fresh review.
- Owner alone approves/merges. No production deployment without separate approval.

## 4. Other product workstreams

Other roadmap work (passenger history/reminders/group booking/fare calendar, operator workflows, growth/retention, advanced integrations and general UI/UX) must be selected from the latest approved roadmap and tracked separately. Do not bundle them into B2 unless the owner explicitly changes scope.

General page UI/UX redesign is separate from the seat-layout editor workstream.

## 5. Cross-cutting quality gates

- Authentication and authorization: role, ownership, account status and session/token validation.
- Data: constraints, transaction safety, migration compatibility, backup/restore strategy.
- Security: CSRF, injection prevention, upload validation, rate limits/abuse resistance and secret hygiene.
- UX: validation, loading/error/empty/conflict states, responsive behaviour and accessibility.
- Tests: unit, route, integration, migration, concurrency and regression tests as applicable.
- Operations: environment configuration, logs, health checks and safe rollback/forward recovery.

## 6. Release gates

A feature is ready for owner review only when acceptance criteria are traceable, implementation and tests are reported honestly, docs are updated, complete diff is inspected and independent QA findings are resolved or explicitly presented. A PR merge does not itself authorize production deployment. Production database migrations, Render changes and releases require separate explicit owner approval.
