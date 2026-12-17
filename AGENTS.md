# Instructions for AI Agents

These instructions apply to every AI coding agent working in this repository, including **Cline** and **Kilo**.

## Required reading before every task

Before planning, reviewing, or changing anything:

1. Read the complete root-level `roadmap.md` from the latest `main` branch.
2. Read the complete root-level `AI_TEAM_GOVERNANCE.md` from the latest `main` branch.
3. Read `README.md` and inspect the relevant source code, tests, configuration, and documentation for the task.
4. Read `docs/PROJECT_DOCUMENTATION_INDEX.md` and the six canonical documents in its prescribed order before broad planning; for a narrowly scoped task, read the index and every document relevant to that task.

Do not rely on an earlier chat, cached context, or a local/stale copy when a newer version exists on `main`. If either required document is missing, unreadable, or ambiguous, stop and ask the project owner for clarification. Do not guess.

## Roadmap authority and scope

- Treat `roadmap.md` as the single source of truth for product phases, priorities, sequencing, and approved objectives.
- Identify the current phase and exact roadmap feature ID before starting work or reviewing a PR.
- Work on only one clearly scoped, owner-approved objective at a time.
- Do not skip phases, expand scope, or change roadmap priorities/status without explicit owner approval.
- Verify the current implementation before assuming a roadmap item is unfinished.
- If the task conflicts with the roadmap or governance, stop and raise the conflict.

## Agent responsibilities

### Cline — implementation

- Lead implementation on a focused feature branch; never develop directly on `main`.
- State the phase, feature ID, scope, and acceptance criteria before coding.
- Make the smallest coherent change, add/update relevant tests, and run applicable checks.
- Report exact commands and results; distinguish PASS, FAIL, NOT RUN, and BLOCKED.
- Commit and push the feature branch, then create or update one PR targeting `main`.
- Include the phase/feature ID, acceptance criteria, implementation summary, test evidence, risks, and Kilo QA status in the PR.
- Address review findings on the same PR branch and request re-review.

### Kilo — independent QA

- Act as the independent reviewer of Cline's latest PR diff and latest head commit.
- Verify roadmap alignment, scope, acceptance criteria, security, authorization, data integrity, compatibility, tests, and regression risks.
- Report actionable findings with severity and file/line references where possible.
- Clearly distinguish tests actually run from tests inspected, not run, or blocked.
- Re-review fixes on the updated PR head.
- Do not silently modify Cline's branch. Any separately assigned implementation must use its own branch and PR.

## Owner-only decisions and safety

The human project owner alone may approve/reject PRs, merge into `main`, authorize production releases or rollbacks, change the roadmap, or change repository permissions, branch protections, secrets, billing, infrastructure, or Render settings.

Neither Cline nor Kilo may merge, deploy, enable auto-merge, bypass CI/reviews, weaken safeguards, or expand permissions. Do not introduce paid services, paid APIs, or material new dependencies without explicit owner approval. Preserve the project's existing demo/learning constraints and data-safety rules in `AI_TEAM_GOVERNANCE.md`.

## Completion and handoff

Use GitHub branches, PRs, reviews, and comments as the durable handoff record. Do not claim another agent was notified, triggered, or completed work unless that action is verified. Report blockers honestly and leave the final approval and merge decision to the project owner.

If these instructions conflict with a higher-priority safety requirement or an explicit owner decision, stop and surface the conflict rather than silently proceeding.


## Agent handoff requirements

Before each task, also read docs/AI_TEAM_HANDOFF.md. Cline must update the same PR branch for valid Kilo findings, report the exact new commit SHA and test results, and request a fresh Kilo review. Kilo must state the exact head SHA it reviewed. The owner-mediated handoff is required unless a separately tested and owner-approved automation is documented. A pending Kilo check is not a completed review. No agent may approve, merge, deploy, change production, or modify repository permissions or secrets.
