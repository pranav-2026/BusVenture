# AI Automation and Autonomous Development

## Overview

BusVenture uses GitHub Agentic Workflows for AI-assisted issue triage, bounded implementation and pull-request review. Standard GitHub Actions handle deterministic CI and security checks. Dependabot proposes dependency updates.

The workflow sources are Markdown files in `.github/workflows/*.md`. The pinned GitHub Agentic Workflows compiler validates them and generates executable `*.lock.yml` files. Do not hand-edit generated lock files.

## One-time setup: two separate secrets

This is a personal GitHub repository, so organization-billed Copilot inference is not available. The workflows use a personal Copilot token. A second, separate token is used only to commit the generated workflow and npm lock files.

### 1. Copilot inference token

1. Confirm GitHub Copilot is enabled on your account and that you have remaining agent usage. Copilot Free usage is limited; do not upgrade or enable billing for this project.
2. Create a fine-grained personal access token with the resource owner set to your personal account and **Account permissions → Copilot Requests: Read**. Do not grant repository write permissions to this token.
3. In this repository, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Set the secret name to `COPILOT_GITHUB_TOKEN`.

### 2. Workflow compiler write token

1. Create a second fine-grained personal access token. Set the resource owner to your personal account and repository access to **Only select repositories → BusVenture**.
2. Grant only **Repository permissions → Contents: Read and write** and **Workflows: Read and write**.
3. Add it in **Settings → Secrets and variables → Actions** as `GH_AW_GITHUB_TOKEN`.
4. This token is used only by the trusted compiler job to commit generated npm and agentic workflow lock files. It is not passed to the AI implementation agent.

Never paste either token into source files, issues, comments, chat messages or workflow logs. Do not send tokens to another person.

After both secrets are present, a new push to `automation/phase-1` automatically starts the compiler workflow (the workflow file is not yet on the default branch, so GitHub may not show a manual **Run workflow** button). The workflow strictly compiles the agentic sources, refreshes the npm lockfile, runs application and dependency checks, and commits generated lock files to that branch. Once this PR is merged, manual dispatch is available from the default branch. The initial Phase 1 PR skips its own AI review because the reviewer source file is not present on the base branch yet; subsequent pull requests will be reviewed automatically after activation.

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
- Dependency Audit: `npm audit --audit-level=high` checks the locked npm dependency tree without requiring GitHub's dependency graph feature.
- CodeQL: scheduled and pull-request static security analysis.
- Dependabot: weekly grouped npm and GitHub Actions update proposals.

The starter's vulnerable development packages were upgraded to Vite 6.4.6, Vitest 5.1.2 and jsdom 31.3.0. The final dependency audit passed after the lockfile refresh.

## Compilation and versioning

`.github/workflows/agentic-compile.yml` installs the pinned `gh-aw` v1.5.0 compiler, runs strict compilation, refreshes the npm lockfile, re-runs typecheck/tests/build/npm audit, uploads generated workflow lock files for seven days, and commits lock files to the same branch when `GH_AW_GITHUB_TOKEN` is configured. The compiler action is pinned to its verified v1.5.0 commit.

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

If an AI workflow fails at model authentication, check that `COPILOT_GITHUB_TOKEN` exists, is a fine-grained PAT with **Copilot Requests: Read**, belongs to an account with active Copilot access, and has not expired.

If generated lock files are not committed, check that `GH_AW_GITHUB_TOKEN` exists and has **Contents: Read and write** and **Workflows: Read and write** for this repository. Never paste tokens into issues or support requests.

If the compile workflow fails, open its GitHub Actions run and inspect the compiler diagnostics. Fix the Markdown source, not the generated lock file.
