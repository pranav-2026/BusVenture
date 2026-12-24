# BusVenture — Product Requirements Document

**Status:** Product baseline and implementation target. This document describes intended capabilities, not features already delivered.

## 1. Product summary
BusVenture is a mobile-first bus travel platform connecting passengers, bus operators and administrators. Passengers discover services, compare schedules and fares, select seats and manage bookings. Operators manage fleets, routes, schedules, fares, seat layouts and bookings. Administrators oversee platform quality, users, operators, disputes and abuse.

## 2. Goals
- Make bus discovery and booking clear on mobile and low-powered devices.
- Give operators control over fleets, routes, schedules, fares and seat layouts.
- Prevent double booking and preserve seat and booking identity across layout changes.
- Protect accounts, personal data and privileged operations.
- Provide auditable administration and useful operator analytics.
- Deliver in roadmap order through tested, reviewable increments.

## 3. Non-goals and constraints
- No real-money payment activation without explicit approval and compliant provider setup.
- No production deployment, production-data access or production mutation by agents.
- No paid dependencies, paid AI/API fallback, billing enablement or surprise recurring charges.
- No fabricated operators, schedules, seat availability or payment success.
- Do not collect unnecessary personal data or store card details.
- Free tiers are limited; verify current terms and quotas before adoption.

## 4. Target users and roles
**Passenger:** finds buses, compares routes/times/fares, views seat maps, books, checks history and receives updates.

**Operator:** applies for onboarding, manages buses and versioned seat layouts, routes, stops, schedules, fares, bookings and analytics.

**Administrator:** reviews operators/listings, manages reports and disputes, configures safe platform settings and audits privileged actions.

Authorization must be enforced server-side. Client-supplied roles and user IDs never grant access.

## 5. Functional requirements
| ID | Requirement | Acceptance summary |
|---|---|---|
| FR-01 | Identity and sessions | Secure registration, sign-in/out, recovery and server-side role checks. |
| FR-02 | Passenger profile | Manage profile and verified contact details; verified phone uniqueness where enabled. |
| FR-03 | Operator onboarding | Pending operators cannot publish before approval. |
| FR-04 | Fleet management | Authorized operators manage validated buses. |
| FR-05 | Seat-layout designer | Drag/drop seats, driver, aisle and facilities; geometry validation, alignment, preview and versioning. |
| FR-06 | Routes and stops | Manage ordered stops and route metadata. |
| FR-07 | Schedules and fares | Publish dated services referencing an exact layout version. |
| FR-08 | Discovery | Search/filter by origin, destination, date, time, price and service attributes. |
| FR-09 | Passenger seat map | Show published layout and server-authoritative availability. |
| FR-10 | Holds and booking | Expiring holds and transactional booking; database prevents double booking. |
| FR-11 | Booking lifecycle | Details, history, cancellation and refund states. |
| FR-12 | Payments | Provider adapter, test mode and verified idempotent webhooks; real money gated by approval. |
| FR-13 | Notifications | Reliable booking and operational notifications. |
| FR-14 | Operator dashboard | Correctly scoped bookings, occupancy and operational metrics. |
| FR-15 | Administration | Moderation, operator approval, disputes, abuse controls and audit logs. |
| FR-16 | Growth | Referrals, offers and loyalty with abuse prevention and clear terms. |

## 6. Critical business rules
- Seat availability is authoritative on the server.
- A seat has at most one active confirmed booking for a trip.
- Holds expire and release inventory safely.
- Booking and inventory reservation are transactional and idempotent.
- A published trip references an immutable seat-layout version.
- Layout edits cannot silently invalidate confirmed bookings or rewrite historical seat labels.
- Payment state changes require verified provider callbacks; browser redirects are not proof of payment.
- Admin actions require server-side authorization and audit records.

## 7. Non-functional requirements
Responsive mobile-first UI; keyboard accessibility; secure defaults; server-side validation; parameterized SQL; least privilege; tests for authorization, concurrency, migrations, booking integrity and webhook idempotency; clear loading/error/empty states; privacy-conscious logs; maintainable typed modules.

## 8. Success measures
- No double booking in concurrency tests.
- No unauthorized cross-role or cross-tenant access in security tests.
- Seat labels and booking references remain stable through layout changes.
- Core passenger/operator flows pass end-to-end tests.
- Critical accessibility and security findings are resolved before launch.
- Production readiness is documented and explicitly approved before deployment.

## 9. Delivery and change control
See [ROADMAP.md](../ROADMAP.md). Agents select the highest-priority unfinished, dependency-ready objective, verify implementation state, and deliver one bounded increment at a time. Material scope changes must be justified in a PR and reflected in this PRD and roadmap. Proposed APIs, tables and screens are not necessarily implemented.
