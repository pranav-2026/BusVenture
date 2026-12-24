# AI Automation and Autonomous Development

## Overview

BusVenture's primary development loop is a scheduled autonomous roadmap agent. It runs daily at 04:00 India Standard Time, reads the roadmap and product documents, inspects the actual codebase and open PRs, selects the next unfinished dependency-ready objective, implements one bounded increment, adds tests, runs QA and opens a PR. No human-created issue, slash command or manual workflow dispatch is required to start this loop.

The agentic workflow sources are `.github/workflows/roadmap-autonomous.md`, `.github/workflows/pr-review.md`, `.github/workflows/pr-autofix.md`, `.github/workflows/agent-implement.md` and `.github/workflows/issue-triage.md`. GitHub Agentic Workflows compiles each Markdown source into a generated `.lock.yml` file. Do not hand-edit generated lock files.

## One-time setup: repository write token

Copilot inference uses the built-in GitHub Actions token. Every Copilot-powered workflow declares `copilot-requests: write`; no separate `COPILOT_GITHUB_TOKEN` secret or personal inference token is required. The workflows set top-level `model-routing: false` to avoid a provider/router catalogue mismatch that caused `no_route` failures, while retaining the Copilot CLI's normal model selection.

The only required repository secret is `GH_AW_GITHUB_TOKEN`:

1. Create a fine-grained personal access token restricted to this repository.
2. Grant Repository permissions → Contents: Read and write and Workflows: Read and write.
3. Add it under repository Settings → Secrets and variables → Actions as `GH_AW_GITHUB_TOKEN`.
4. This token is used only by the trusted compiler workflow and isolated safe-output jobs to commit generated workflow/npm lock files and trigger CI on agent-created PRs. It is never passed to the AI agent.

Never paste tokens into source files, issues, comments, chat messages or logs. Do not grant the compiler token account-wide or production access.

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

Issue triage runs only for newly opened or reopened user issues. It explicitly ignores `[aw]` workflow-generated reports, and automatic failure/detection issue reporting is suppressed to prevent recursive issue floods. Full failure diagnostics remain available in GitHub Actions run logs. After this PR is merged, `cleanup-agent-noise.yml` automatically closes historical `[aw]` failure/detection reports using strict generated-report markers; it leaves ordinary user issues untouched.

The revised reviewer is active on the bootstrap PR itself (PR #7) as a validation run, so the bootstrap and subsequent PRs are reviewed. It is COMMENT-only and advisory; a clean review is not a substitute for human approval.

## Deterministic checks and maintenance

- CI: TypeScript typecheck, automated tests and production build.
- Dependency Audit: npm audit --audit-level=high.
- CodeQL: pull-request and scheduled static security analysis.
- Dependabot: weekly grouped npm and GitHub Actions update proposals.
- Agentic compiler: pinned gh-aw v1.5.0, strict validation and generated lock files. Copilot workflows pin the account-advertised `gpt-5.6-luna-free-auto` model, disable automatic routing, and declare same-provider `gpt-4o-mini`/`gpt-4.1` fallbacks for transient upstream errors. The runtime selector's eligible-provider list omitted Copilot, so unpinned `auto` selection failed even though Copilot's model catalogue was available. The generated lock files compile this fallback chain successfully.

## Free-tier limitations

The schedule is automatic, but execution is not unlimited. GitHub Actions minutes/concurrency and Copilot Free inference/agent usage are subject to quotas, eligibility and provider policy. If a quota is exhausted or authentication fails, the agent must stop safely. No paid model fallback, billing enablement or subscription is authorized. This setup cannot promise continuous 24/7 work for free.

## Governance and production boundary

Human review/approval remains required for PR merges. The AI reviewer cannot approve. No agent may access production credentials/data, alter production resources, enable live payments or deploy. Production release requires explicit approval.

## Compilation

The compiler workflow runs when agentic Markdown sources change. It strictly compiles, refreshes the npm lockfile, runs application checks and commits generated lock files using GH_AW_GITHUB_TOKEN. The manual Run workflow control is available after the workflow is present on the default branch. During bootstrap, qualifying pushes to the phase branch trigger compilation automatically.
