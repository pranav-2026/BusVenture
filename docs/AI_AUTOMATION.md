# AI Automation and Autonomous Development

## Overview

BusVenture uses GitHub Agentic Workflows for AI-assisted issue triage, bounded implementation and pull-request review. Standard GitHub Actions handle deterministic CI and security checks. Dependabot proposes dependency updates.

The workflow sources are Markdown files in `.github/workflows/*.md`. The pinned GitHub Agentic Workflows compiler validates them and generates executable `*.lock.yml` files. Do not hand-edit generated lock files.

## One-time AI setup

This is a personal GitHub repository. Organization-billed Copilot inference via `copilot-requests: write` is not available here. The workflows therefore use a fine-grained personal access token for Copilot inference.

1. Confirm that GitHub Copilot is enabled on your account and that you have remaining agent usage. Copilot Free usage is limited; do not upgrade or enable billing for this project.
2. Create a fine-grained personal access token from your GitHub account. Set the resource owner to your personal account and grant **Account permissions → Copilot Requests: Read**. Do not grant repository write access to this token.
3. In this repository, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Set the secret name to `COPILOT_GITHUB_TOKEN` and paste the token value.
5. Never put the token in source files, issues, comments, chat messages or workflow logs.

The GitHub Actions token is separate: the agent itself receives read-only repository permissions. Validated safe-output jobs create comments and implementation pull requests with narrowly scoped write access.

## How to use the workflows

### Automatic issue triage
Create or edit an issue. The triage workflow posts one comment with category, priority, missing details and suggested acceptance criteria.

### Request implementation
Create a task using the **AI-ready development task** issue template. After reviewing the issue, the repository owner comments:

```text
/agent implement
```

The worker will inspect the repository, implement a bounded change, add tests, run available checks and open a pull request. It does not merge or deploy.

### Automatic pull-request review
When a pull request is opened or updated, the review workflow examines the diff and posts actionable findings. It is restricted to COMMENT reviews and cannot approve or merge.

### Deterministic checks
- CI: TypeScript typecheck, automated tests and production build.
- Dependency Review: checks dependency changes on pull requests.
- CodeQL: scheduled and pull-request static security analysis.
- Dependabot: weekly grouped npm and GitHub Actions update proposals.

## Compilation and versioning

`.github/workflows/agentic-compile.yml` installs the pinned `gh-aw` v1.5.0 compiler, runs strict compilation, re-runs application checks, and commits generated lock files to the same branch. The compiler action is pinned to its verified v1.5.0 commit.

After changing an agentic workflow's frontmatter, the compiler workflow regenerates the lock files. Changes to the Markdown instructions are also tracked in version control.

## Autonomy boundaries

- AI implementation is issue-driven and owner-triggered, not an unrestricted background process.
- AI-generated code is submitted as a pull request; no direct pushes to `main`.
- AI review cannot approve a pull request.
- Dependency updates are proposed, not auto-merged.
- Do not enable auto-merge until branch protection and required checks are configured and verified.
- No production secrets, production data, real payments, production deployments, billing or paid services are accessible to these workflows.
- A successful CI run and AI comment do not replace a substantive human review.
- GitHub Agentic Workflows and Copilot quotas may change; inspect current account usage before increasing automation frequency.

## Troubleshooting

If an AI workflow fails at model authentication, check that `COPILOT_GITHUB_TOKEN` exists, is a fine-grained PAT with **Copilot Requests: Read**, belongs to an account with active Copilot access, and has not expired. Do not paste the token into an issue or support request.

If the compile workflow fails, open its GitHub Actions run and inspect the compiler diagnostics. Fix the Markdown source, not the generated lock file.
