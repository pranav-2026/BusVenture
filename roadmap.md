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

Only the project owner may change roadmap priorities, reorder phases, approve exceptions, merge PRs or authorize releases. A roadmap edit must be proposed explicitly and reviewed as its own change.
