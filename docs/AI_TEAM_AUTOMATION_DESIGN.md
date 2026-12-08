# BusVenture: Automatic Cline–Kilo Handoff Design

**Status:** Proposed implementation; not enabled  
**Owner approval:** This design is being prepared as a reviewable PR. It does not authorize activation, secret creation, merging, deployment, or production access.  
**Repository:** `pranav-2026/BusVenture`

## 1. Intended result

For an owner-approved, non-draft pull request targeting `main`:

1. Cline implements the task on one feature branch and opens the PR.
2. Kilo's GitHub App automatically reviews the PR.
3. When Kilo posts its completed review summary, a dedicated Cline SDK correction worker receives the summary and the matching inline findings.
4. Cline proposes corrections only to files already changed in that PR.
5. Trusted workflow steps validate the changes and tests before pushing a normal, non-force commit to the same PR branch.
6. Kilo automatically reviews the updated PR head.
7. The loop stops after a small fixed number of attempts or on any uncertainty/failure.
8. The owner reviews the final diff, CI and Kilo report, then alone decides whether to approve and merge.

This is supervised autonomy. No automation may approve, merge, enable auto-merge, deploy, change production, alter secrets/permissions, or bypass checks.

## 2. Important product distinction

The worker uses the official `@cline/sdk` package to run a separate, short-lived Cline agent in GitHub Actions. It is **not** a remote-control API for the owner's existing Cline Cloud Agent browser session. The SDK is the documented Cline agent runtime intended for CI/CD and automation.

Kilo Code Reviews use Kilo's GitHub App. Kilo documents automatic reviews on PR open/update/reopen/ready events, and its review summary contains the marker `<!-- kilo-review -->`. In this repository, actual Kilo review comments have been observed from `kilo-code-bot[bot]` (GitHub App bot ID 240665456). The workflow must verify both the exact bot identity and the marker; arbitrary comments must never trigger an agent.

## 3. Trigger and handoff contract

The correction workflow may listen only for `issue_comment` created/edited events, and must proceed only when all checks pass:

- repository is exactly `pranav-2026/BusVenture`;
- comment author is exactly `kilo-code-bot[bot]` (bot ID 240665456);
- comment body contains the exact `<!-- kilo-review -->` marker;
- the issue is a pull request, not an ordinary issue;
- PR is open, non-draft, targets `main`, and its head repository is this same repository;
- PR is not authored by the automation bot;
- the comment is the current Kilo summary for the current PR head SHA;
- the review has finished (a Kilo in-progress 👀 reaction or missing completed summary is not a trigger);
- the same Kilo summary event has not already been processed.

The worker must fetch the latest Kilo review and inline comments for that review ID, not mix historical comments from earlier commits into the current task. It must capture the PR head SHA before starting and verify it again before publishing.

## 4. Cline SDK execution boundary

The SDK worker must use a deliberately restricted custom-tool set. It must not enable unrestricted built-in shell, terminal, browser, web-fetch, MCP, or arbitrary network tools.

Permitted tools should be limited to:

- list the current PR changed files;
- read repository text files needed for context, excluding secrets and runtime/user data;
- write a file only when that path is already in the PR's changed-file list and is not a protected governance, workflow, secret, deployment, or production configuration path.

The agent must receive only the Kilo findings, PR metadata, relevant repository instructions, and a workspace path. It must not receive a GitHub token, Neon credentials, Render credentials, production environment variables, or any other deployment/database secret.

The model-provider key is needed for the SDK request. It must be a dedicated repository Actions secret (proposed name: `CLINE_SDK_API_KEY`), never printed, copied into task files, passed to shell commands, or made available to repository code. The agent must not have a general shell or network tool that could read or exfiltrate it. A dedicated model/provider and cost limit must be chosen by the owner before activation.

Pin the SDK to an explicitly reviewed version and commit the package lockfile. Do not install an unpinned `latest` package at runtime.

## 5. Trusted workflow stages

Keep privileged and untrusted work in separate jobs:

### A. Intake job

- Runs from the trusted default-branch workflow definition.
- Uses a read-only GitHub token to validate the PR, author, review marker, review ID, current head SHA, changed-file list, and correction-cycle state.
- Writes a bounded task manifest and Kilo findings to an artifact.
- Does not check out or execute PR code.
- Does not expose a write-capable token to the SDK.

### B. Cline SDK job

- Checks out the exact validated PR head into an ephemeral runner.
- Receives the dedicated model key only for the SDK process.
- Runs the Cline SDK with the restricted custom tools above; no shell tool and no GitHub token.
- Has a strict timeout, maximum iterations, input/output limits, and maximum changed-file count.
- Produces a patch plus a machine-readable report; it cannot push or call GitHub.
- The job fails closed if the SDK returns no valid patch, changes protected paths, exceeds limits, or reports a blocker.

### C. Validation job

- Runs separately without the model key or write token.
- Revalidates every changed path and patch boundary.
- Applies the patch only in a fresh checkout of the exact original head SHA.
- Runs the repository's relevant tests and checks.
- Refuses to publish if tests fail, the patch is malformed, protected paths changed, or the PR head moved.
- Never changes tests merely to conceal a regression.

### D. Publish job

- Runs only after successful validation.
- Re-fetches the PR and verifies it is still open, targets `main`, and has exactly the original head SHA.
- Uses a narrowly scoped GitHub Actions token only in this trusted publishing step.
- Creates one ordinary commit and pushes to the same feature branch with no force push.
- Cannot approve, merge, deploy, edit secrets, change repository settings, or write to production.
- Posts a status comment with the reviewed SHA, correction attempt number, commit SHA, and test results.

After the push, Kilo's GitHub App should review the new PR head automatically. The next correction cycle must wait for Kilo's new completed summary for that new SHA.

## 6. Loop and failure controls

- Maximum: 3 automatic correction attempts per PR head/task cycle.
- One correction run per PR at a time; serialize runs.
- Deduplicate by Kilo summary comment ID and head SHA.
- Never run on stale Kilo feedback.
- Never run on draft, closed, fork-originated, or non-`main` PRs.
- Never treat a missing Kilo review, a queued review, or a pending CI check as a pass.
- Stop and notify the owner on test failure, stale head, conflicting comments, protected-file request, unsupported change, timeout, SDK error, or exhausted attempts.
- No auto-merge or deployment under any circumstances.
- Log metadata and outcomes, but never log API keys, credentials, or full secret-bearing environment data.

## 7. Required tests before enabling

Use a dedicated test PR or test repository. Demonstrate all of the following:

1. A genuine Kilo summary from the verified bot triggers exactly one run.
2. A human comment containing the marker does not trigger a run.
3. A different bot, ordinary issue, fork PR, draft PR, closed PR, or non-`main` PR does not trigger a run.
4. Duplicate delivery of the same event does not create duplicate commits.
5. Historical Kilo comments are not passed as current findings.
6. The worker cannot execute shell commands, access GitHub credentials, or read secret/runtime files.
7. The worker cannot write files outside the PR changed-file allowlist.
8. Protected files, workflows, governance, roadmap, secrets, deployment files, and production configuration cannot be modified.
9. A stale PR head causes publishing to stop without a push.
10. Failed tests, malformed patches, timeouts, and exhausted attempts stop safely.
11. A successful correction creates a normal commit on the same PR branch and causes Kilo to review the new head.
12. No workflow can approve, merge, enable auto-merge, deploy, access production, or change repository permissions/secrets.

## 8. Owner setup required before activation

The workflow must remain disabled or fail closed until the owner has:

- enabled Kilo Code Reviews for this repository in the Kilo dashboard;
- reviewed and approved the selected model/provider and expected costs;
- created the dedicated `CLINE_SDK_API_KEY` secret after the implementation PR is reviewed;
- confirmed that the GitHub Actions token has only the permissions needed for the trusted publish step;
- reviewed the SDK version, lockfile, security tests, and correction limits.

Do not ask the owner to paste any API key into a chat, PR, issue, source file, or workflow YAML. Secret entry must happen directly in GitHub repository Actions secrets.

## 9. Current state

Until this design is implemented, tested, reviewed, merged by the owner, and explicitly activated:

- the existing `.github/workflows/cline-kilo-correction.yml` remains paused;
- the owner-mediated handoff in `docs/AI_TEAM_HANDOFF.md` remains the active process;
- the separate OpenRouter proposal workflow remains manual-only;
- PR #20 and all application code remain untouched by this integration work.
