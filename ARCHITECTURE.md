# BusVenture — Architecture

## Architecture principles
- Keep the application modular and typed.
- Separate browser UI, server-side business logic, persistence and external providers.
- Treat all browser input and external callbacks as untrusted.
- Prefer portable standards and free-tier-compatible services, but verify current limits and account requirements before provisioning.
- Do not make provider-specific assumptions that prevent later migration.

## Authoritative application stack
- **Web:** React, TypeScript and Vite.
- **API/runtime:** TypeScript on Cloudflare Workers using a lightweight HTTP framework such as Hono.
- **Database:** Neon PostgreSQL.
- **Data access:** Drizzle ORM with versioned SQL migrations.
- **Authentication:** Better Auth, configured and reviewed for the selected runtime and database.
- **Object storage:** provider adapter; select a zero-cost eligible option only after verifying current limits and terms. Keep private files private.
- **CI:** GitHub Actions.
- **Hosting:** Cloudflare Workers / Pages where compatible with the chosen app structure and free-tier requirements.

This is the authoritative stack for BusVenture 2.0 and all roadmap work. Do not revert to Flask or introduce a second backend framework. The architecture describes the chosen software stack; it does not claim that all provider resources are provisioned or that free quotas are guaranteed.

## Logical modules
- Identity and access
- Passenger profiles
- Operator onboarding and fleet
- Routes, stops and schedules
- Seat-layout templates and seat inventory
- Search and discovery
- Booking and seat holds
- Payments and refunds
- Notifications
- Analytics
- Administration and audit

## Data and consistency
PostgreSQL is the source of truth for users, operators, schedules, seat inventory, holds and bookings. Use foreign keys, unique constraints and transactions to enforce invariants. Use idempotency keys for booking/payment operations where appropriate.

Seat layout definitions should be versioned. A published schedule references a specific layout version so later edits do not silently change a passenger's existing booking.

## Security boundaries
- Browser clients never receive database credentials or provider secrets.
- Authorization is enforced by API handlers and database access patterns, not by hiding UI controls.
- Admin actions require explicit role checks and audit records.
- Payment webhook signatures must be verified before state changes.
- File access uses private objects and short-lived authorized access where supported.

## Environments
- **Development:** isolated resources and test data.
- **Staging:** non-production data, test credentials and test payment mode only.
- **Production:** separate credentials and data. No agent may access or modify production resources without explicit user approval.

## Operations
Before adopting a provider, verify current free-tier limits, required payment details, data-region options, sleep/retention behaviour and any egress or overage charges. Never enable billing to bypass a quota. Document deployment and recovery procedures before production launch.
