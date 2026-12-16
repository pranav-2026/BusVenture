# BusVenture Product Roadmap

**Status:** Owner-maintained planning document  
**Current planning sequence:** Phase 1 is reported complete; Phase 2 is the next feature phase.  
**Authority:** This file is the single source of truth for product phases, priorities and sequencing. Cline, Kilo and repository automation must follow the latest version on `main`.

> **How to interpret status:** A feature listed under a future phase is planned, not implemented. Do not mark work complete based only on this document. Verify the code, tests and relevant pull requests. Phase 1 is recorded as complete based on the supplied project update; PR #11 was described as open for review at the time this roadmap was prepared, so its merge status must be checked separately.

---

## 1. Product direction and guardrails

BusVenture is a Flask bus-booking learning/demo application. Its current implementation uses SQLite; an owner-approved technical-enablement exception is proposed below to migrate the application to Neon PostgreSQL, Neon Managed Better Auth and Neon Object Storage. The roadmap should improve the passenger booking experience, operator/fleet capabilities, and platform growth in small, reviewable increments.

### Non-negotiable development principles

1. **Prefer free and open-source solutions.** Do not introduce paid services or APIs without explicit owner approval.
2. **Database direction (approved exception):** Migrate the application database from SQLite to Neon PostgreSQL under the approved technical-enablement exception in Section 7. This supersedes the former SQLite-for-now default for this migration only.
3. **Authentication direction (approved exception):** Replace the current Flask-Login credential flow with Neon Managed Better Auth, while preserving application roles and enforcing authorization server-side. Follow the security and compatibility requirements in Section 7.
4. **Keep payments simulated.** Do not add real payment collection or gateway integration without explicit owner approval.
5. **Maintain backwards compatibility.** Prefer additive changes and preserve existing booking, seat-allocation and ownership guarantees.
6. **Test every change.** Add focused regression tests and keep the existing suite passing. A 100% coverage target is aspirational, not a reason to write low-value tests or weaken meaningful assertions.
7. **Protect real users and data.** This is currently a demo/learning application, not a production-ready commercial ticketing platform. Do not use real passenger or payment data.
8. **No deployment or merge by agents.** The project owner alone approves PRs, merges to `main`, changes production settings and releases.

---

## 2. Phase 1 — Foundation and quick wins

<badge>Reported complete</badge>

The supplied project update records these eight items as implemented in PR #11:

| ID | Feature | Recorded status |
|---|---|---|
| F1.1 | Maintenance mode enforcement | Complete |
| F1.2 | PNR / booking reference lookup | Complete |
| F1.3 | Bus maintenance expiry alerts | Complete |
| F1.4 | Bus utilisation report | Complete |
| F1.5 | Print-friendly ticket CSS | Complete |
| F1.6 | Search loading states | Complete |
| F1.7 | First-booking welcome coupon | Complete |
| F1.8 | FAQ / Help Centre | Complete |

**Verification note:** The supplied update says all eight were implemented and tested, and that PR #11 was open for review. Verify PR #11's current state and the current `main` implementation before treating these as merged or deployed.

---

## 3. Phase 2 — Passenger experience enhancements

**Objective:** Make discovery, booking and post-booking journeys clearer and more convenient.

### High priority

| ID | Feature | Description | Effort |
|---|---|---|---|
| P1.1 | Advanced seat map | Improve the existing seat map with clear, accessible, color-coded availability and selection states. Preserve server-side seat validation. | Medium |
| P1.2 | Journey history | Let passengers review past trips and booking history with appropriate ownership checks. | Medium |
| P1.3 | Journey reminders | In-app reminders before departure, initially targeting 24-hour and 2-hour reminders. Requires reliable scheduling/background processing. | Medium |
| P1.4 | Group booking | Support booking adjacent seats for a group while preventing seat conflicts and preserving atomic allocation. | Medium |
| P1.5 | Fare calendar | Compare available fares across nearby travel dates. | Medium |

### Medium priority

| ID | Feature | Description | Effort |
|---|---|---|---|
| P2.1 | Women's safety preferences | Clearly present eligible women-only/nearby seating preferences where supported by the operator's seat configuration. Avoid implying a safety guarantee. | Medium |
| P2.2 | Add-on services | Optional items such as blanket or pillow, with transparent availability and pricing. Insurance is excluded unless separately approved and legally reviewed. | Low |
| P2.3 | Multi-stop journeys | Search and book trips with intermediate stops, including route and seat-allocation logic. | High |
| P2.4 | Booking reschedule | Change a booking's date or time with explicit fare-difference, seat-conflict and cancellation rules. | High |

---

## 4. Phase 3 — Operator and fleet management

**Objective:** Improve operator onboarding, fleet oversight and business insight.

### High priority

| ID | Feature | Description | Effort |
|---|---|---|---|
| O1.1 | Operator onboarding workflow | Application, review, approval and activation workflow with auditable status changes. | Medium |
| O2.1 | Driver performance tracking | Summaries of assigned trips, passenger ratings and on-time performance, subject to reliable data availability. | Medium |
| O3.1 | Route profitability report | Route-level revenue versus recorded expenses, with clear assumptions and exportable reporting. | Medium |

### Medium priority

| ID | Feature | Description | Effort |
|---|---|---|---|
| O4.1 | Bulk operator communication | Admin announcements to operators, with delivery/read status where practical. | Low |
| O5.1 | Driver verification tracking | Track background-check/verification status and review dates. This is status tracking, not a background-check service. | Low |
| O6.1 | Dynamic pricing suggestions | Advisory demand/revenue suggestions; no automatic fare changes without owner/operator approval. | High |

### Low priority

| ID | Feature | Description | Effort |
|---|---|---|---|
| O7.1 | Multi-language support foundation | Prepare translation structure and identify initial languages. Full translation is tracked as a long-term capability in Phase 5. | High |
| O8.1 | Wallet feasibility | Define wallet use cases, accounting, refund and regulatory implications before implementation. Actual stored-value functionality remains a long-term item. | High |

---

## 5. Phase 4 — Growth and retention

**Objective:** Encourage repeat usage and reward service quality without compromising transparent pricing.

| ID | Feature | Description | Effort |
|---|---|---|---|
| G1.1 | Referral program | Refer-a-friend rewards with abuse prevention and clear eligibility rules. | Low |
| G2.1 | Birthday / anniversary offers | Optional targeted offers based on customer-provided dates and consent. | Low |
| G3.1 | Off-peak discounts | Discount suggestions or campaigns for low-demand travel periods, with operator/admin controls. | Medium |
| G4.1 | Operator leaderboard | Performance rankings using transparent, fair metrics and adequate data quality. | Low |

---

## 6. Phase 5 — Advanced and long-term capabilities

**Objective:** Add integrations and platform capabilities only when infrastructure, budget, privacy and operational readiness support them.

| ID | Feature | Description | Effort | Dependencies / conditions |
|---|---|---|---|---|
| A1.1 | Real-time GPS tracking | Show a bus's live location on a map. Existing simulated tracking is not live GPS. | High | GPS device/data provider, consent, reliability and operating cost review |
| A2.1 | WhatsApp / SMS confirmations | Send booking confirmations and important updates through messaging channels. | Medium | Approved third-party provider, opt-in, templates and ongoing cost approval |
| A3.1 | Full multi-language UI | Translate passenger, operator and admin interfaces, including date/number formatting and translated content. | High | Translation files, review process and language support |
| A4.1 | Wallet / stored balance | Pre-loaded balance, ledger, top-up, refunds and reconciliation. | High | Payment gateway, security, accounting and legal/regulatory review |
| A5.1 | Advanced rescheduling | Extend the Phase 2 reschedule capability with robust seat-conflict handling and operational rules. | High | Phase 2 booking-reschedule foundation |
| A6.1 | Multi-stop journey expansion | Extend Phase 2 multi-stop booking for complex route/segment inventory. | High | Correct segment-based seat allocation |
| A7.1 | Dynamic pricing expansion | More advanced demand-based fare recommendations and analytics. | High | Reliable analytics data and operator governance |

**De-duplication rule:** Phase 2/3 contain the initial foundations for rescheduling, multi-stop journeys, language support and wallet feasibility. Phase 5 is the later, expanded capability—not a second independent implementation of the same feature.

---

## 7. Technical roadmap and enabling work

### 7.1 Owner-approved technical-enablement exception — Neon migration

**Approval:** The project owner explicitly approved this exception in the BusVenture planning conversation on 8 December 2026. This is an approved direction and scope for implementation; it does not mean implementation, testing, merge or deployment is complete.

**Purpose:** Move the application off its current SQLite database and legacy credential flow to the already provisioned Neon services. The Render-hosted database may start fresh; existing Render database records do not need to be migrated.

**Approved scope:**

1. **Neon PostgreSQL:** Replace the application's SQLite production database configuration with Neon PostgreSQL using SQLAlchemy-compatible connectivity and versioned schema migrations. Keep SQLite only where it remains useful for isolated tests, if supported by the test suite.
2. **Neon Managed Better Auth:** Use Neon Managed Better Auth for registration, sign-in and identity. Integrate it with the existing Flask application through a documented, server-verified authentication bridge. Map authenticated external identities to application user records; preserve passenger/operator/admin authorization semantics and operator approval requirements. Never trust client-supplied role claims.
3. **Neon Object Storage:** Store bus photos in the existing private `uploads` bucket using S3-compatible server-side access. Keep credentials in environment secrets, not source control. Use authenticated access or appropriately scoped signed URLs; do not make the bucket public as a shortcut.
4. **Fresh application data:** Because the owner has confirmed that the Render database can start fresh, do not build a legacy SQLite/Render data import as part of this migration. Provide safe schema initialization/migration instructions and any required initial-admin bootstrap procedure without hardcoding credentials.
5. **Configuration and operations:** Document required environment variables and setup for local development and Render. Keep secrets out of logs, commits and chat. Ensure `.env.local` and other secret-bearing files are ignored by Git.
6. **Compatibility:** Review and update models, queries, transaction handling, migrations, uploads, tests and deployment configuration for PostgreSQL and the chosen auth/storage integrations. Avoid unrelated product features or broad refactors.

**Security and delivery guardrails:**

- Existing password hashes from the legacy Flask authentication system are not assumed to be portable to Managed Better Auth. Since the data store starts fresh, new users will register through Better Auth; do not silently create accounts with insecure/default passwords.
- Keep application roles and privileged actions under trusted server-side control. Verify auth tokens/sessions cryptographically using the provider-supported mechanism, validate issuer/audience/expiry, and prevent account-linking by unverified email alone.
- Preserve CSRF protections for state-changing browser requests, secure cookie/session settings, ownership checks, booking/seat-allocation invariants and audit behavior.
- Do not expose Neon database credentials, Better Auth secrets, S3 access keys or signed upload credentials to browser code or repository files.
- Keep the Object Storage bucket private unless the owner separately approves a public-access design.
- Add regression and integration tests for database connectivity/configuration, authentication/session bridging, role enforcement, and photo upload/access controls. Report tests actually run; do not claim a deployment or live integration test that was not performed.
- Work on a feature branch and submit a reviewable PR. AI agents may not merge, change production secrets/settings, or deploy. Only the project owner may approve merges and releases.

**Status tracking:** This exception is **approved for implementation**. Track PostgreSQL migration, Better Auth integration, Object Storage integration, QA, owner review, merge and release as separate states. Do not mark this roadmap item complete until the Definition of Done in Section 9 is satisfied.


1. **Database scalability:** Continue with SQLite for now. Evaluate PostgreSQL using measured concurrency and deployment requirements before proposing a migration.
2. **Background jobs:** Evaluate a lightweight scheduler or a free/open-source queue for reminders, expiry alerts and reports. Account for the current hosting environment and process persistence.
3. **API layer:** Consider a documented REST API when a mobile client or external integration is approved. Preserve authorization and rate-limit sensitive endpoints.
4. **Testing and quality:** Expand unit, integration and security regression coverage. Keep tests meaningful; do not change assertions simply to make a build pass.
5. **Observability:** Add structured logs and actionable error reporting without logging secrets, credentials or unnecessary personal data.
6. **Accessibility and responsive design:** Include keyboard navigation, semantic markup, contrast and mobile usability in UI acceptance criteria.
7. **Data protection:** Define retention, consent and access controls before adding messaging, location, wallet or personal-date features.

---

## 8. Priority and sequencing policy

The phase order is the default delivery sequence:

1. Phase 1 — complete; verify its merge/release state.
2. Phase 2 — next planned product phase.
3. Phase 3 — operator and fleet management.
4. Phase 4 — growth and retention.
5. Phase 5 — advanced integrations and long-term capabilities.

Within a phase, use the stated priority and effort as planning guidance—not as permission to start multiple features at once. The owner or project coordinator should select a single, clearly scoped objective for each implementation task.

### Historical planning notes (not a current dated commitment)

Earlier planning notes mentioned PR #11 review, test edge cases, documentation and CI/CD; operator onboarding and route profitability; referral offers; GPS, languages and wallet capabilities. Those notes used 2024–2025 dates and checkmarks that may no longer reflect repository reality. They are retained only as historical context and must not override the phase order and feature status above.

No calendar dates or delivery promises are assigned in this roadmap. Set dates only after reviewing current project status, dependencies and available capacity.

---

## 9. Definition of done for roadmap items

A roadmap item may be marked **Complete** only when:

- Its acceptance criteria are explicit and satisfied.
- Implementation is present in the repository and reviewed.
- Relevant automated tests pass; test results are reported accurately.
- Security, authorization, data-integrity and regression implications are addressed.
- Documentation is updated where needed.
- The project owner has approved and merged the PR.

A PR being opened, code being committed, or an agent reporting success does not by itself make a roadmap item complete. Track implementation, QA, owner approval, merge and release as separate states.

---

## 10. Instructions for AI development agents

### Cline — implementation

- Read the latest `roadmap.md` from `main` before planning or coding.
- Identify the current phase, exact feature ID and unfinished acceptance criteria.
- Implement only the owner-approved objective; avoid unrelated refactors and speculative scope.
- Include the phase and feature ID in the PR description.
- If the roadmap is missing, ambiguous or inconsistent with the requested task, stop and ask the owner.

### Kilo — independent QA

- Read the same latest `roadmap.md` from `main`.
- Verify the PR's phase and feature ID exist and are correctly sequenced.
- Check every change against the feature's description, constraints and acceptance criteria.
- Report roadmap misalignment as a finding, even if the code appears technically correct.
- If roadmap alignment cannot be established, mark it blocked rather than assuming.

### Owner authority

<<<<<<< HEAD
Only the project owner may change roadmap priorities, reorder phases, approve exceptions, merge PRs or authorize releases. A roadmap edit must be proposed explicitly and reviewed as its own change.
=======
Only the project owner may change roadmap priorities, reorder phases, approve exceptions, merge PRs or authorize releases. A roadmap edit must be proposed explicitly and reviewed as its own change.

---

# Segment B — BusVenture product completion programme

**Owner-requested sequence:** B1 → B2 → B3 → B4 → B5 → B6. This programme supplements the earlier product roadmap; it does not erase or silently rewrite its historical phases. Work one focused objective at a time. Preserve existing features and use the current repository implementation as the source of truth.

## B1 — Security foundation

**Current delivery:** PR #40, `feature/segment-b-phase1-security-foundation`.

- Scope includes phone-number uniqueness, login/registration abuse controls, disposable-email checks, honeypot protection, generic authentication failures, security event logging, and safer file uploads.
- Reported latest head: `0ef0d398ca81f09970f936d6dcea0e12e70754b9`.
- CI test and Kilo review checks were reported successful; all 18 inline review threads were resolved at the time this programme was drafted.
- Email verification and SMS/phone OTP ownership verification remain explicitly deferred. Unique phone numbers must not be described as verified ownership.
- **Completion gate:** independent QA of the exact final head, owner review and merge. Any phone-index migration must be reviewed separately, backed up and explicitly approved before execution against production.

## B2 — Advanced visual bus seat-layout designer (next implementation objective)

**Outcome:** Operators can design and preview a bus interior using a visual editor, with a validated geometry model rather than arbitrary CSS-only positioning.

**Scope and acceptance criteria:**
1. Provide a bus top-view canvas with a right-side component palette and clear selected-component properties.
2. Support draggable and keyboard-operable placement of seats, driver position, steering wheel, doors, windows, aisle, stairs, sleeper upper/lower berths, washroom and emergency exits. Components must have appropriate orientation, dimensions and labels.
3. Support bus dimensions, row/column spacing, aisle width, seat spacing and 2+2, 2+1, sleeper and semi-sleeper templates where the geometry is valid.
4. Use a versioned, persisted layout definition with stable component IDs and normalized geometry. The server must validate dimensions, component types, seat identifiers, overlaps, boundaries, aisle/exit access and capacity; client validation alone is insufficient.
5. Auto-align and distribute components, prevent invalid overlaps, provide undo/redo, reset, preview and clear validation messages.
6. Generate stable passenger-facing seat identifiers and ensure the passenger seat map, booking validation, holds and booked-seat records all use the same server-authoritative layout.
7. Preserve legacy 2+2/2+1 layouts and existing bookings. Do not change a bus layout after trips/bookings exist unless a separately reviewed migration proves existing seat labels and reservations remain unchanged. Default to locking the layout.
8. Add unit, route, persistence, authorization, geometry/property-based, migration-compatibility and browser interaction tests. Document the layout schema.

**Non-goals:** no rewrite of booking/payment/authentication; no client-trusted seat allocation; no production migration or deployment in the feature PR.

## B3 — Passenger acquisition, referrals, offers and loyalty

**Outcome:** Improve new-user conversion and repeat bookings with transparent, abuse-resistant growth features.

- Audit and reuse existing registration, coupon, welcome-offer and loyalty-point foundations before adding anything. Do not duplicate existing features.
- Add a referral programme with unique codes, attribution, eligibility, reward states, expiry, limits and anti-self-referral/fraud controls.
- Improve welcome offers, campaign coupons, student/festival/off-peak promotions and loyalty earning/redemption rules with clear terms and operator/admin controls.
- Add passenger-facing offer discovery and reward history; ensure pricing and discounts are recalculated and validated server-side at checkout.
- Add tests for duplicate claims, multiple accounts, coupon stacking, cancellation/refund reversals, race conditions and reward ledger integrity.
- No paid messaging, CAPTCHA, marketing, analytics or external provider without explicit owner approval. Respect consent and data minimisation.

## B4 — Operator dashboard and intelligent analytics

**Outcome:** Give operators actionable, accurate operational and business insight.

- Audit the existing operator dashboard, Stage 8 fleet/driver/expense tools and Stage 9 admin analytics first; extend existing reports rather than creating duplicates.
- Add operator-scoped KPIs for bookings, revenue (clearly labelled as demo/simulated where applicable), occupancy, route performance, fleet utilisation, cancellations and upcoming trips.
- Add date filters, drill-downs and CSV exports with consistent definitions and server-side operator ownership checks.
- Add useful fleet, bus, driver/staff, trip manifest and maintenance summaries using only data the system actually stores.
- Any forecasts or recommendations must be labelled estimates; never imply real-time GPS, real settlements or certified accounting where integrations do not exist.
- Test aggregation accuracy, time zones/date boundaries, empty datasets, operator isolation, large datasets and export correctness.

## B5 — UI/UX scope boundary (page redesign handled separately)

**Owner instruction (2026-12-16):** Do not undertake general UI/UX redesign or page-level visual changes as part of this Segment B programme. Another ChatGPT conversation has a separate task for the other pages.

- Exclude general passenger, operator and admin page redesign, global themes, navigation restyling, homepage redesign and unrelated responsive/layout polish from B2–B6.
- Do not continue, expand, merge or modify PR #41 as part of this programme. Its UI/UX work belongs to the separate task/chat and must be coordinated there.
- The only UI/UX work included here is the interface strictly necessary for B2's bus seat-layout customization editor: its canvas, component palette, properties, controls, validation feedback, preview and accessible drag/keyboard interactions.
- Preserve existing page appearance and behaviour outside that editor. Do not alter unrelated templates, CSS, navigation or shared components.
- If a shared component change is genuinely unavoidable for the seat-layout editor, keep it minimal, isolated and document the reason in the B2 PR.

## B6 — Final security, performance and production-readiness audit

**Outcome:** Produce evidence-based release readiness, not a claim of perfection.

- Audit authentication, authorization, operator/tenant isolation, IDOR, CSRF, XSS, SQL injection, upload handling, rate limits, secrets, logging and dependency vulnerabilities.
- Review every schema change and migration, including rollback/backup strategy and data-preservation behaviour.
- Test concurrency and booking/seat-hold integrity, query performance, pagination, large reports, caching and resource limits appropriate to the actual hosting plan.
- Run the full automated suite, security regression tests, template/route smoke tests and a documented end-to-end passenger/operator/admin test matrix.
- Verify environment configuration, health checks, observability, backup/recovery and release/rollback instructions.
- Separate development/staging verification from production. No production database mutation, secret/configuration change, merge or Render deployment without explicit owner approval.

## Shared delivery gates for B2–B6

Every objective must have a focused branch and PR, explicit acceptance criteria, tests for new and existing behaviour, accurate PASS/FAIL/NOT RUN/BLOCKED reporting, independent Kilo review of the exact latest commit, and a correction/re-review cycle for genuine findings. Preserve the existing Flask/Jinja application and current database/auth integrations unless a separately approved architecture change is required. Do not introduce paid services or unapproved dependencies. The owner alone approves merges and releases.

**Status rule:** A feature is complete only after implementation, independent QA, passing required checks, owner approval and merge. A PR or agent completion report alone is not completion.
>>>>>>> cc817a7a (docs: limit Segment B UI work to seat-layout editor)
