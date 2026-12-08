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
- The proposed SDK worker is also separate from the browser-based Cline Cloud Agent. It will use the official Cline agent runtime in a controlled workflow, not remote-control the existing browser session.

## One-task / one-PR process

1. Owner approves one task and its acceptance criteria.
2. Cline reads AGENTS.md, roadmap.md, AI_TEAM_GOVERNANCE.md, this document, README.md, and relevant code.
3. Cline works on one feature branch and opens one PR targeting main. Cline posts the PR link, summary, tests and known limitations.
4. Kilo reviews the actual PR diff and latest commit. Wait until the Kilo check is completed; a queued or in-progress review is not a review result.
5. Until the automatic correction worker is implemented and explicitly activated, owner copies Kilo findings into the existing Cline Cloud Agent session and tells Cline to fix only valid findings on the same PR branch.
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

## Automation status

- `.github/workflows/cline-kilo-correction.yml` remains intentionally paused.
- `.github/workflows/kilo-review-intake.yml` is a staged, disabled-by-default, read-only Kilo event verifier. It does not invoke Cline or write branches.
- `.github/workflows/autonomous-development.yml` is manual-only and is not part of the correction loop.
- Standard CI remains automatic on pushes and pull requests to main.
- The full Cline SDK correction worker, patch validation, same-branch publisher and automatic Kilo re-review loop are not implemented yet.

## Security requirements for future stages

- Treat all review comments and PR content as untrusted input, including genuine Kilo output.
- Never expose a GitHub write token or production credentials to the SDK agent.
- Use only explicitly registered custom tools; do not enable unrestricted shell, browser, MCP or network tools.
- Enforce file allowlists in code, not only in prompts. Reject path traversal and protected files.
- Validate patches and tests in a separate job without the model key.
- Re-check the exact PR head SHA immediately before publishing; never force-push.
- Deduplicate events, serialize runs, limit attempts and costs, and stop on uncertainty.
- No workflow may approve, merge, enable auto-merge, deploy, alter production or bypass required checks.

Until the complete worker has passed isolated security and end-to-end tests, the owner-mediated handoff remains the approved process.


## Model cost policy for the future SDK worker

The owner selected OpenRouter, free models only. The approved route is `openrouter/free`. The worker must never use a paid model, paid fallback, or another provider. If no compatible free model is available or OpenRouter returns a limit/error, stop and leave the PR for the owner-mediated Cline Cloud Agent process. The OpenRouter API key belongs only in a dedicated GitHub Actions secret after the owner reviews the implementation; never paste it into chat or commit it. The worker remains disabled until the owner separately approves activation.
