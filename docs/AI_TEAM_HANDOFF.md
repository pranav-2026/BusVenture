# BusVenture AI Team Handoff

The authoritative automation map and current operational status are maintained in [AI Automation](AI_AUTOMATION.md). Read that document before starting or changing agent automation.

## Current owner-controlled process

1. The owner approves one task and its acceptance criteria.
2. Cline Cloud Agent implements on one feature branch and opens one PR.
3. GitHub CI runs; Kilo independently reviews the latest PR head.
4. Until the single correction orchestrator is implemented, security-tested and explicitly activated, the owner hands valid Kilo findings to the existing Cline Cloud Agent session.
5. Cline fixes the same PR branch, reports exact tests/results and pushes an update.
6. Kilo reviews the updated head.
7. The owner alone approves and merges. Production changes require separate explicit approval.

## Required PR report

- Scope and acceptance criteria
- Changed files and implementation summary
- Exact tests run and results; clearly mark NOT RUN/BLOCKED
- Exact commit SHA reviewed by Kilo
- Each finding marked FIXED, NOT APPLICABLE with evidence, or BLOCKED
- Remaining risks and limitations
- Waiting for owner approval

## Important distinction

Cline Cloud Agent, Kilo's GitHub App, and the Cline SDK worker are separate products/processes. A Kilo comment does not itself trigger the owner's browser-based Cline session. The SDK worker is a separate GitHub Actions process and must not be described as connected until the complete event-to-validation-to-publish workflow has been implemented and verified.

Never enable the intake or worker switches independently as a substitute for the complete orchestrator. Never give the model a GitHub write token, production credentials, unrestricted shell/network tools, or merge/deploy authority.
