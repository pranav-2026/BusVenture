# BusVenture AI Team Handoff (Owner-Controlled)

**Status:** Active operating procedure  
**Owner:** Project owner  
**Applies to:** ChatGPT, Cline Cloud Agent, Kilo Code Review, GitHub Actions and OpenRouter proposal automation.

## The simple rule

Cline writes code. Kilo independently checks it. Cline fixes valid findings. Kilo checks the new version. The owner alone decides whether to approve and merge. No agent or workflow may merge or deploy.

## These tools are not one shared chat

- Cline Cloud Agent is the implementation workspace used by the owner at the Cline web dashboard.
- Kilo Code Review is a separate GitHub App. It reports review results on pull requests.
- The old GitHub Actions correction workflow ran a separate Cline CLI process. That is not the owner's Cline Cloud Agent session. It did not push fixes to the PR and did not guarantee a Kilo re-review.
- Therefore, until a secure, supported API integration with Cline Cloud Agents is proven, the handoff from Kilo to Cline is owner-mediated through the PR link and Cline dashboard. Do not claim an automatic agent-to-agent handoff occurred.

## One-task / one-PR process

1. Owner approves one task and its acceptance criteria.
2. Cline reads AGENTS.md, roadmap.md, AI_TEAM_GOVERNANCE.md, this document, README.md, and relevant code.
3. Cline works on one feature branch and opens one PR targeting main. Cline posts the PR link, summary, tests and known limitations.
4. Kilo reviews the actual PR diff and latest commit. Wait until the Kilo check is completed; a queued or in-progress review is not a review result.
5. If Kilo reports findings, owner copies the findings into the existing Cline Cloud Agent session (or starts a correction task in Cline) and tells Cline to fix only valid findings on the same PR branch. Cline must not open a duplicate PR.
6. Cline pushes a new commit to the same PR and reports the commit SHA, files changed, tests run and test results.
7. Kilo must review the latest commit again. Findings from an older commit are not proof that the new commit is clean.
8. Repeat steps 5–7 until findings are resolved, explicitly not applicable with evidence, or blocked and escalated to the owner.
9. Owner independently reviews the PR summary, full diff, CI and latest Kilo result. Only the owner approves and merges.
10. Production deployment, production database changes, secrets, permissions, billing and infrastructure changes require separate explicit owner approval.

## Required PR status report

Cline must post this checklist in the PR conversation and keep it current:

- [ ] Scope and acceptance criteria satisfied
- [ ] Implementation summary and changed files supplied
- [ ] Tests run, with exact results; mark not-run checks honestly
- [ ] Kilo reviewed the latest head commit
- [ ] Every Kilo finding is FIXED, NOT APPLICABLE (with evidence), or BLOCKED
- [ ] Re-review completed after the last code change
- [ ] No secrets or production changes
- [ ] Waiting for owner approval

Kilo's report must identify the exact commit SHA reviewed, severity, file/line, reason, and expected correction. It must distinguish tests run from tests not run.

## Review and correction rules

- A Kilo queued or in-progress status is pending, not approval.
- A new commit makes the previous review potentially stale. Re-review the new head.
- CI failure blocks owner approval until explained and resolved or explicitly accepted by the owner.
- Never change tests merely to hide a regression.
- Do not use PR labels as the only trigger for correction. Labels are metadata, not a reliable agent message channel.
- Do not run a second Cline CLI agent in GitHub Actions and describe it as the owner's Cline Cloud Agent.
- Do not send an OpenRouter or other API key to an untrusted PR checkout or agent process with access to arbitrary repository code.
- Do not download patches from Actions and apply them automatically to a developer PR without a separate security design, path validation, provenance checks and owner-approved test plan.

## Automation status

- .github/workflows/cline-kilo-correction.yml is intentionally paused. It is a safe informational no-op and does not read secrets, check out PR code, modify branches, or call agents.
- .github/workflows/autonomous-development.yml is manual-only. It is a separate bounded OpenRouter proposal generator and may create a draft PR after validation. It is not part of the Cline/Kilo correction loop. Do not re-enable its schedule without owner approval.
- Standard CI remains automatic on pushes and pull requests to main.
- Kilo's GitHub App may automatically start a review, but the owner must wait for completion and Cline must be explicitly given findings through the supported Cline Cloud Agent interface.

## Proposed SDK-based automation

A separate design proposal now exists at [docs/AI_TEAM_AUTOMATION_DESIGN.md](AI_TEAM_AUTOMATION_DESIGN.md). It describes a dedicated Cline SDK correction worker, verified Kilo-only triggers, restricted file tools, isolated validation and publishing stages, stale-head protection, and bounded retries.

**This is a proposal, not an active integration.** The correction workflow remains paused until the implementation is completed, security-tested, independently reviewed, merged by the owner, and explicitly activated. The proposed SDK worker is separate from the owner's existing Cline Cloud Agent browser session.

## Future automation requirements

Do not restore automatic correction until all of the following are demonstrated in a test repository or isolated test PR:

1. A documented, supported way to invoke the Cline SDK correction agent (or actual Cline Cloud Agent if a supported public API becomes available).
2. A verified event-to-task handoff that captures Kilo's findings and the exact PR head SHA.
3. Least-privilege credentials, isolated untrusted-code handling, no production secrets, and no write-capable token exposed to untrusted code.
4. A correction commit pushed only to the intended feature branch, with stale-head protection and no force push.
5. A Kilo re-review triggered on the new head and a clear terminal status.
6. Loop limits, timeouts, duplicate-event protection, cost limits, audit logs and owner-visible failure reporting.
7. Tests proving that no workflow can approve, merge, deploy, alter production, or bypass required checks.

Until then, the owner-mediated handoff above is the approved process.
