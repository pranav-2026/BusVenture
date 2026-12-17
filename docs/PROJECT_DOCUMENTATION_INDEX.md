# BusVenture — Canonical Project Documentation

**Status:** Baseline documentation set; owner review required.  
**Repository:** `pranav-2026/BusVenture`  
**Last reviewed against:** `main` on 17 December 2026.

This directory contains the six canonical product and engineering documents. These documents explain the system; they do not override owner decisions, the root `roadmap.md`, `AI_TEAM_GOVERNANCE.md`, or the actual code and migrations.

## Required reading order

1. [Product Requirements Document (PRD)](PRD.md) — what BusVenture should do and for whom.
2. [Technical Requirements Document (TRD)](TRD.md) — how the system is built and its technical constraints.
3. [Application Flow Document](APP_FLOW.md) — user journeys, states and transitions.
4. [Design Brief](DESIGN_BRIEF.md) — visual and interaction principles, including the seat-layout editor.
5. [Backend ERD and Schema](BACKEND_ERD.md) — data entities, relationships and integrity rules.
6. [Implementation Plan](IMPLEMENTATION_PLAN.md) — delivery sequence, dependencies, tests and release gates.

## Authority and conflict rules

- Root `roadmap.md` remains the only authority for approved phase order and feature priorities.
- `AI_TEAM_GOVERNANCE.md` remains the authority for agent roles, branch/PR process, owner approval and deployment restrictions.
- `AGENTS.md` defines mandatory agent reading and task procedure.
- Source code, tests and applied migrations describe what is actually implemented. A document must never turn a planned feature into a claim of completion.
- If these documents conflict with an explicit owner decision or each other, stop and record the conflict; do not choose silently.
- These documents are a baseline assembled from repository evidence and owner decisions. Items marked **Needs owner decision**, **Planned**, or **Not implemented** are not implementation authorization.

## Current known reconciliation items

1. The roadmap currently identifies Phase 2 as the next product phase. Recent owner direction separately calls the current work Segment B/B2 and includes both the advanced seat-layout designer and passenger seat-map/booking integration in B2. The owner must reconcile the roadmap labels and sequencing before an agent changes roadmap status.
2. The roadmap and older README material contain historical SQLite/Flask-Login descriptions. The owner-approved technical exception and current code use Neon PostgreSQL and Managed Better Auth direction. Verify live configuration and migrations before changing deployment or schema.
3. The application has demo/simulated payment and tracking behaviour. Do not describe these as real integrations.
4. General page-wide UI/UX redesign is outside Segment B seat-layout scope; separate UI work is tracked independently. The seat-layout editor itself is in scope.

## Change control

Update the relevant document in the same feature PR when requirements, interfaces, flows, schema, design or sequencing change. Keep changes focused. Include a documentation impact note in every feature PR. Only the project owner may approve roadmap changes, merges and production actions.
