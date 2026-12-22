# BusVenture AI Team and Workflow Roles

BusVenture uses event-driven GitHub automation. The roles below are implemented as separate, narrowly scoped workflows. They may use the same configured Copilot engine; separate workflows do not imply separate model subscriptions or independent human reviewers.

## 1. Product and issue triage
**Trigger:** issue opened, reopened or edited.

**Responsibilities:** classify the request, estimate priority, identify missing information and propose acceptance criteria.

**Authority:** read issue and repository context; post one triage comment. No code changes, assignments, issue closure or production access.

## 2. Implementation worker
**Trigger:** repository owner comments `/agent implement` on a non-PR issue.

**Responsibilities:** inspect the codebase, implement one bounded task, add tests, run available checks and open one pull request.

**Authority:** read-only repository token during agent execution; code changes are submitted through the workflow's constrained pull-request safe output. Protected files fall back to a human review issue. No merge or deployment.

## 3. Quality reviewer
**Trigger:** pull request opened, reopened, marked ready or updated.

**Responsibilities:** review correctness, security, data integrity, tests and maintainability; post actionable inline comments and one consolidated review.

**Authority:** read-only; may submit COMMENT only. It cannot approve, request changes, push code or merge.

## 4. Deterministic CI and security checks
**Trigger:** pull request, main-branch push or scheduled scan.

**Responsibilities:** typecheck, test, build, dependency review and CodeQL analysis.

**Authority:** checks only; no application secrets or production access.

## 5. Dependency maintenance
**Trigger:** weekly Dependabot schedule.

**Responsibilities:** propose grouped npm and GitHub Actions dependency updates as pull requests.

**Authority:** proposes updates; does not auto-merge them.

## Workflow lifecycle
1. A task is recorded as a GitHub issue with observable acceptance criteria.
2. Triage comments identify category, priority and missing details.
3. The repository owner starts implementation by commenting `/agent implement`.
4. The worker opens a pull request with tests and a change report.
5. CI, dependency review and AI review run against the pull request.
6. Defects are corrected in follow-up commits; checks run again.
7. A human reviews and merges the development change. Production remains separately approval-gated.

## Cost and trust boundaries
- Copilot inference uses the repository's `COPILOT_GITHUB_TOKEN` secret in this personal repository.
- Copilot Free has limited agent usage; usage can be exhausted. This setup does not purchase credits or enable billing.
- Agentic workflows run in GitHub Actions and consume the repository's available Actions quota.
- Issue/PR content and source code are untrusted prompt inputs.
- No agent can access production secrets, production databases or payment credentials.
- AI review is advisory, not proof of correctness or a replacement for human review.
