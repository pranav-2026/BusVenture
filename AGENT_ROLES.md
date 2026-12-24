# BusVenture AI Team and Workflow Roles

BusVenture uses scheduled GitHub Agentic Workflows and deterministic GitHub Actions. Separate workflow roles may use the same configured Copilot entitlement; they are not separate paid subscriptions or independent human reviewers.

## 1. Autonomous roadmap product engineer
**Trigger:** Daily schedule at 04:00 India Standard Time; no user-created issue or slash command required.

**Responsibilities:** read the product documents and roadmap, inspect actual implementation, select the next unfinished dependency-ready objective, plan, implement one bounded vertical slice, add tests, run QA and open a PR.

**Authority:** read-only repository access during agent execution; changes submitted through constrained PR safe output. No direct main push, approval, merge or deployment. Stops competing work while a product PR awaits human review.

## 2. Product/issue triage
**Trigger:** Issue opened or reopened; `[aw]` workflow-generated reports are excluded.

**Responsibilities:** classify requests, estimate priority, identify missing details and propose acceptance criteria.

**Authority:** read issue/repository context and post a triage comment. No code changes, assignments or issue closure.

## 3. Optional issue implementation worker
**Trigger:** Repository owner comments /agent implement on a non-PR issue.

**Responsibilities:** implement a bounded issue task, add tests and open a PR.

**Authority:** optional manual fallback only. It is not needed for autonomous roadmap development. No merge or deployment.

## 4. Quality reviewer
**Trigger:** Pull request opened, reopened, marked ready or updated.

**Responsibilities:** review correctness, security, data integrity, tests and maintainability; post actionable findings.

**Authority:** read-only; COMMENT only. It cannot approve, request changes, push code or merge. Its review is advisory.

## 5. Autonomous PR correction and QA follow-through
**Trigger:** An AI review is submitted or CI, dependency audit or CodeQL completes with failure.

**Responsibilities:** identify the matching roadmap-agent PR, verify actionable review findings or failing checks, fix only confirmed defects, add regression tests, rerun checks and push a correction to the same PR.

**Authority:** constrained push-to-pull-request-branch safe output, limited to PRs titled with the [roadmap-agent] prefix. No new PR for a correction, no merge or deployment. It does nothing when there are no actionable findings.

## 6. Deterministic CI and security checks
**Trigger:** Pull request, main-branch push or scheduled scan.

**Responsibilities:** typecheck, tests, build, npm audit and CodeQL analysis.

**Authority:** checks only; no application secrets or production access.

## 7. Dependency maintenance
**Trigger:** Weekly Dependabot schedule.

**Responsibilities:** propose grouped npm and GitHub Actions dependency updates as PRs.

**Authority:** proposes updates; does not auto-merge them.

## Autonomous lifecycle
1. The daily roadmap agent wakes automatically.
2. It reads the roadmap and product documents, inspects code and open PRs, and chooses the next unfinished objective.
3. It implements one bounded increment, tests it and opens a PR.
4. CI, dependency audit, CodeQL and advisory AI review run.
5. The correction agent fixes verified review findings and CI/security failures on the same roadmap-agent PR.
6. The roadmap agent pauses competing product work until the human reviews/merges or closes the PR.
7. After the PR is merged, the next scheduled run continues from the updated roadmap/code.
8. Production deployment remains separately approval-gated.

## Cost and trust boundaries
- Copilot inference uses the built-in GitHub Actions token with `copilot-requests: write`; `GH_AW_GITHUB_TOKEN` is separate and reserved for trusted compiler and isolated safe-output writes.
- Copilot Free inference/agent usage is limited and may be exhausted. No paid upgrade or billing is authorized.
- GitHub Actions minutes and concurrency are subject to account/repository quotas.
- No workflow can guarantee uninterrupted free execution.
- Agentic workflows run with least privilege. Issue/PR content and source code are untrusted.
- No agent can access production secrets, production databases or payment credentials.
- AI review is advisory, not proof of correctness or a replacement for human review.
