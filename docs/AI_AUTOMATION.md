# AI Automation and Autonomous Development

## Overview

BusVenture's primary development loop is a scheduled autonomous roadmap agent. It runs daily at 04:00 India Standard Time, reads the roadmap and product documents, inspects the actual codebase and open PRs, selects the next unfinished dependency-ready objective, implements one bounded increment, adds tests, runs QA and opens a PR. No human-created issue, slash command or manual workflow dispatch is required to start this loop.

The workflow source is .github/workflows/roadmap-autonomous.md. GitHub Agentic Workflows compiles Markdown sources into generated .lock.yml files. Do not hand-edit generated lock files.

## One-time setup: separate secrets

This personal GitHub repository uses a personal Copilot token for inference and a separate token only for committing generated workflow/npm lock files.

### 1. Copilot inference token

1. Confirm GitHub Copilot is enabled and that the account has remaining eligible agent/inference usage.
2. Create a fine-grained personal access token with Account permissions → Copilot Requests: Read.
3. Do not grant repository write permissions to this token.
4. Add it under repository Settings → Secrets and variables → Actions as COPILOT_GITHUB_TOKEN.
5. Every Copilot-powered agent workflow must also declare `copilot-requests: write` in its workflow `permissions` block. This grants the workflow token permission to request Copilot inference; it is separate from the PAT's account-level Copilot Requests: Read permission.

Copilot Free usage is limited. Do not upgrade or enable billing for BusVenture.

### 2. Workflow compiler write token

1. Create a second fine-grained personal access token, restricted to only this repository.
2. Grant Repository permissions → Contents: Read and write and Workflows: Read and write.
3. Add it as GH_AW_GITHUB_TOKEN.
4. This token is used by the trusted compiler workflow and an isolated safe-output step to push an empty commit that allows CI to run on agent-created PRs. It is not passed to the AI roadmap agent.

Never paste tokens into source files, issues, comments, chat messages or logs.

## Autonomous roadmap development

- Schedule: daily at 04:00 India Standard Time (22:30 UTC).
- The agent reads AGENTS.md, ROADMAP.md, docs/PRD.md, docs/WIREFRAMES.md, docs/ERD.md, docs/API.md, PRODUCT_SPEC.md, ARCHITECTURE.md and SECURITY.md.
- It inspects the current code, tests and open PRs before choosing work.
- It chooses the earliest incomplete, dependency-ready roadmap objective, verifies it is not already implemented, and delivers one bounded vertical slice.
- It adds tests, runs typecheck/tests/build and opens a PR with acceptance criteria and evidence.
- It pauses competing product work while a product PR awaits human review/merge.
- It never pushes to main, approves, merges or deploys.

The existing owner-triggered /agent implement workflow remains only as an optional manual fallback. It is not required for normal roadmap progress.

## PR review and QA

When a PR is opened or updated, the AI reviewer checks correctness, security, data integrity, tests and maintainability. It is COMMENT-only and advisory; it cannot approve or merge. Deterministic CI, dependency audit and CodeQL provide independent checks. The autonomous worker must run its own tests before opening a PR and must report exact results.

Issue triage runs only for newly opened or reopened user issues. It explicitly ignores `[aw]` workflow-generated reports, and automatic failure/detection issue reporting is suppressed to prevent recursive issue floods. Full failure diagnostics remain available in GitHub Actions run logs.

## Deterministic checks and maintenance

- CI: TypeScript typecheck, automated tests and production build.
- Dependency Audit: npm audit --audit-level=high.
- CodeQL: pull-request and scheduled static security analysis.
- Dependabot: weekly grouped npm and GitHub Actions update proposals.
- Agentic compiler: pinned gh-aw v1.5.0, strict validation and generated lock files.

## Free-tier limitations

The schedule is automatic, but execution is not unlimited. GitHub Actions minutes/concurrency and Copilot Free inference/agent usage are subject to quotas, eligibility and provider policy. If a quota is exhausted or authentication fails, the agent must stop safely. No paid model fallback, billing enablement or subscription is authorized. This setup cannot promise continuous 24/7 work for free.

## Governance and production boundary

Human review/approval remains required for PR merges. The AI reviewer cannot approve. No agent may access production credentials/data, alter production resources, enable live payments or deploy. Production release requires explicit approval.

## Compilation

The compiler workflow runs when agentic Markdown sources change. It strictly compiles, refreshes the npm lockfile, runs application checks and commits generated lock files using GH_AW_GITHUB_TOKEN. The manual Run workflow control is available after the workflow is present on the default branch. During bootstrap, qualifying pushes to the phase branch trigger compilation automatically.
