# BusVenture — Product Requirements Document (PRD)

**Status:** Baseline; owner review required.  
**Product:** BusVenture  
**Audience:** Passengers, bus operators and platform administrators.

## 1. Product summary

BusVenture is a web-based bus discovery, booking and operator-management application. It provides passenger booking journeys, operator fleet/trip management and administrator oversight. The current repository is a Flask application with a growing set of booking, operations and admin capabilities. It must not be represented as a fully production-ready commercial ticketing platform.

## 2. Users and goals

- **Passenger:** discover trips, compare options, select seats, maintain traveller details, book, view tickets and manage post-booking information.
- **Operator:** manage owned buses, routes, trips, stops, drivers, vehicle information, expenses and operational reports.
- **Administrator:** govern operator and passenger accounts, platform settings, bookings, audit/security signals and business reports.
- **Project owner:** approve product scope, roadmap changes, PR merges and production actions.

## 3. Product outcomes

1. Make bus discovery and seat selection understandable.
2. Preserve reliable seat allocation and prevent double booking.
3. Give operators safe, ownership-scoped fleet and trip tools.
4. Give administrators auditable controls and useful operational visibility.
5. Keep authentication, authorization and personal data protected.
6. Make development repeatable through explicit requirements, architecture and acceptance criteria.

## 4. Functional capability baseline

The repository contains implementations for passenger registration/authentication flows, trip search, bus/route/trip records, seat maps and holds, bookings, demo payment state, ticket/PNR verification, traveller profiles, boarding/drop stop selections, notifications, favourites, complaints, reviews, coupons/loyalty, operator fleet and trip tools, driver/vehicle records, expenses, commission/payout/refund records, admin tools, analytics, fraud alerts and audit logs.

This is a repository inventory, not a claim that every capability has passed production verification. Refer to the source, tests and current deployment for actual status.

## 5. Segment B / B2 product scope

Recent owner direction places the following together in B2:

- An operator-facing advanced bus seat-layout designer.
- A bus canvas/outline with a right-side component panel for adding seats and relevant bus elements (including driver area/seat where applicable).
- Drag-and-drop placement with geometry-based alignment and predictable snapping.
- Passenger seat-map and booking integration in the same B2 delivery, not deferred to a separate feature PR.
- Preservation of existing seat labels, bookings and active seat holds.
- Compatibility with existing 2+2 and 2+1 layouts and existing trip/booking rules unless an approved requirement explicitly changes them.

### B2 acceptance outcomes

- Operators can construct and edit a valid layout using supported components.
- Layout coordinates and component types are validated on the server; browser-submitted geometry is untrusted.
- Saved layout is deterministic and renders consistently in operator and passenger views.
- Passenger seat selection maps to stable seat identifiers and existing booking/hold records.
- Existing seat labels and historical booking/hold references are not silently renumbered or lost.
- Invalid, overlapping, out-of-bounds or unsupported configurations are rejected with actionable feedback.
- Concurrent booking and hold conflicts remain protected by database constraints and transaction-safe server logic.
- Migration is reviewed, additive where possible, reversible/operationally safe, and tested against representative existing records.
- Tests cover layout validation, persistence, rendering contract, booking integration, holds, concurrency and regression.

## 6. Non-functional requirements

- Security: server-side authentication and role/ownership authorization; safe input validation; CSRF protections for browser mutations; rate limiting/abuse controls where implemented.
- Integrity: database constraints and transaction boundaries enforce unique seat allocation and booking invariants.
- Accessibility: semantic controls, keyboard support where practical, clear focus states and non-color-only status indicators.
- Responsiveness: passenger and operator experiences work on supported mobile and desktop viewports.
- Maintainability: modular code, clear naming, documented interfaces, focused tests and one authoritative document per concern.
- Privacy: collect only necessary data; do not expose credentials, tokens or private storage objects.
- Reliability: explicit failure states; never report a booking or payment as successful before the server confirms it.

## 7. Explicit exclusions and limitations

- Real payment gateway, UPI, banking, refund settlement or payout transfer: not included; payment/refund behaviour remains simulated unless separately approved.
- Real GPS hardware/live tracking, AIS-140/VLTD or VAHAN integration: not included.
- SMS, WhatsApp and email delivery: not assumed enabled.
- Sleeper upper/lower berth layouts: not assumed implemented; requires explicit scope.
- General redesign of unrelated pages is excluded from Segment B seat-layout work and handled separately.
- No production data migration from legacy SQLite is required under the owner-approved fresh Render database decision; do not infer that production is safe to reset.

## 8. Product decisions needing explicit approval

- Reconciliation of Segment B/B2 naming and sequencing with root roadmap Phase 2.
- Exact supported seat/component catalogue and whether non-seat elements are persisted as layout objects.
- Whether sleeper/berth layouts are in scope (currently excluded from baseline).
- Any change to payment, tracking, notification, pricing or data-retention behaviour.

## 9. Definition of done

A requirement is complete only when its acceptance criteria are implemented, relevant tests pass, security/data integrity are reviewed, documentation is updated, Kilo has independently reviewed the exact PR head, and the owner approves and merges the PR. Merge and production release are separate decisions.
