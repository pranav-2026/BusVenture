# BusVenture — Technical Requirements Document (TRD)

**Status:** Baseline; verify against current code before implementation.  
**Last reviewed:** 17 December 2026.

## 1. Current technical shape

- Web application: Python / Flask application factory and route modules.
- Rendering: server-rendered Jinja templates with browser JavaScript and CSS.
- Persistence: SQLAlchemy models; owner-approved production direction is Neon PostgreSQL. Confirm the active connection configuration and migration state before operating on any database.
- Identity: owner-approved Neon Managed Better Auth integration with a server-side Flask authorization bridge. Application roles remain controlled by trusted server-side records.
- File storage: owner-approved private Neon Object Storage `uploads` bucket for bus photos; do not expose storage credentials to the browser.
- Hosting: Render. GitHub is the source-control and review record.
- Tests: pytest suite plus repository CI and worker/script tests where relevant.

## 2. Architecture boundaries

1. Browser requests are untrusted. Validate all inputs on the server.
2. Flask route/service logic owns business rules and authorization.
3. SQLAlchemy models and database constraints enforce relational integrity.
4. Authentication proves identity; application records determine passenger/operator/admin privileges.
5. Object storage access is mediated by server authorization or appropriately scoped signed access.
6. External services are optional dependencies and must fail safely.
7. AI agents operate through scoped branches and PRs; they do not merge or deploy.

## 3. Required engineering constraints

- Use parameterized ORM/query APIs; do not concatenate untrusted values into SQL.
- Enforce operator ownership on every read/write involving operator-owned resources.
- Enforce passenger ownership on bookings, profiles, tickets and notifications.
- Enforce admin privileges server-side for platform-wide actions.
- Preserve CSRF protections for state-changing browser requests and secure cookie settings.
- Validate authentication tokens/sessions cryptographically and reject invalid issuer, audience, expiry or signature.
- Do not trust role/status claims supplied by the client.
- Do not link local accounts solely because email strings match; require verified identity and explicit safe linking rules.
- Keep secrets in GitHub/Render/Neon secret configuration, never source files, commits, browser bundles or logs.
- Keep Object Storage private; validate file type, size and ownership.
- Use database transactions and constraints for booking, seat holds, payment-state transitions and layout updates.
- Use versioned, reviewed migrations for schema changes. Do not rely on ad hoc production `create_all()` or manual SQL edits.
- Keep dependencies free/open-source by default; new paid services or material dependencies require owner approval.

## 4. Seat layout and booking technical contract

The seat-layout designer must produce a versioned, validated layout representation with stable seat identifiers. A layout revision must not silently change the identity of a seat already referenced by a booking or active hold.

- Separate display geometry (position, dimensions, rotation, row/column and aisle spacing) from stable seat identity and booking state.
- Persist a stable seat key for each bookable seat; labels are display data and must remain compatible with existing records.
- Define canvas coordinate units and normalization once; document origin, orientation, bounds, snapping grid and supported rotations.
- Validate allowed component types, unique IDs, seat keys, bounds, overlap rules and layout limits on the server.
- Treat passenger availability as derived from bookings/holds for the selected trip, not as mutable layout configuration.
- Keep seat reservation and booking operations atomic and protected by database uniqueness/locking strategy supported by PostgreSQL.
- Apply layout changes only under an explicit policy for buses with trips, bookings or active holds. Preserve existing trip seat maps and historical references.
- Use an explicit layout version/snapshot association where needed so future layout edits do not rewrite past journeys.

## 5. API and error behaviour

Document each new route/API with method, path, authentication requirement, role/ownership policy, request schema, response schema, status codes and side effects. Return safe, consistent validation/conflict errors. Do not leak stack traces, SQL, tokens or secrets to users.

## 6. Database and migration requirements

- PostgreSQL is the approved production database direction; verify Neon branch/environment before any migration or deployment action.
- Keep development and production credentials and branches separate.
- Migrations must be reviewed, tested on a disposable/development database and checked for existing data compatibility.
- B2 migration must preserve current seat labels, bookings and active holds. Include pre/post migration verification and rollback/forward-recovery notes.
- Never run a production migration, reset or deployment without separate explicit owner approval.

## 7. Observability and testing

Add structured, privacy-conscious logs for critical booking, authentication and administrative transitions. Do not log passwords, tokens, full payment credentials or unnecessary personal data.

Required test layers: unit validation; route/authorization tests; database integration tests; migration tests; concurrency/seat-hold tests; browser interaction tests where supported; regression suite. Report exact commands and distinguish PASS, FAIL, NOT RUN and BLOCKED.

## 8. Deployment constraints

Render deployment and production Neon configuration are owner-controlled. A merged PR does not imply production deployment. Agents must not modify Render settings, production secrets, production database state or release configuration.
