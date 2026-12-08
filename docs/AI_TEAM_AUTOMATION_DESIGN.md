# BusVenture: Automatic Cline–Kilo Handoff Design

**Status:** Staged implementation; automatic correction is not enabled.  
**Owner approval:** This design does not authorize activation, secret creation, merging, deployment, or production access.  
**Repository:** `pranav-2026/BusVenture`

## 1. Intended result

For an owner-approved, non-draft pull request targeting `main`:

1. Cline implements the task on one feature branch and opens the PR.
2. Kilo's GitHub App automatically reviews the PR.
3. A verified Kilo review summary is handed to a dedicated Cline SDK correction worker.
4. Cline proposes corrections only to files already changed in that PR.
5. Trusted workflow steps validate changes and tests before pushing a normal, non-force commit to the same PR branch.
6. Kilo automatically reviews the updated PR head.
7. The loop stops after a small fixed number of attempts or on any uncertainty/failure.
8. The owner reviews the final diff, CI and Kilo report, then alone decides whether to approve and merge.

This is supervised autonomy. No automation may approve, merge, enable auto-merge, deploy, change production, alter secrets/permissions, or bypass checks.

## 2. Product distinction

The worker will use the official `@cline/sdk` package to run a separate, short-lived Cline agent in GitHub Actions. It is **not** a remote-control API for the owner's existing Cline Cloud Agent browser session.

Kilo Code Reviews use Kilo's GitHub App. Kilo documents automatic reviews on PR open/update/reopen/ready events. BusVenture has observed completed Kilo summary comments from `kilo-code-bot[bot]` (GitHub App bot ID 240665456) containing `<!-- kilo-review -->`. The workflow verifies both the exact bot identity and marker.

## 3. Staged rollout

### Stage A — completed in this repository

The Kilo intake workflow listens for new PR comments but remains disabled unless the owner sets the repository variable `CLINE_KILO_INTAKE_ENABLED=true`.

When enabled, it:
- checks the exact repository, Kilo bot login and numeric bot ID;
- requires the Kilo summary marker;
- rejects human comments, ordinary issues, forks, drafts, closed PRs and PRs not targeting `main`;
- fetches the current PR head and commit date using read-only GitHub access;
- rejects a Kilo summary older than the current head commit;
- writes a small manifest containing the summary, comment ID and exact head SHA;
- retains the manifest for one day.

It does **not** check out PR code, invoke Cline, receive a model API key, write to a branch, or publish a commit.

### Stage B — separate Cline SDK worker (not yet implemented)

The Cline SDK worker must use the documented `Agent` API with an explicit custom-tool list. It must not enable built-in shell, terminal, browser, web-fetch, MCP or arbitrary network tools. The worker's file tools must enforce a path allowlist in code, including symlink/path traversal protection and protected-path denials.

The model key must be a dedicated Actions secret, available only to the SDK process. No GitHub token, Neon/Render credential, production environment variable or deployment secret may enter the SDK process or prompt.

### Stage C — validation and publishing (not yet implemented)

Separate jobs must validate the generated patch against the original PR head, run tests without model or write credentials, re-check the PR head immediately before publishing, then use a narrowly scoped token to push one normal commit to the same feature branch. No force push, approval, merge, auto-merge, deployment or production access is allowed.

After publishing, Kilo must review the new PR head. The next correction cycle must wait for a new completed Kilo summary.

## 4. Loop and failure controls

- Maximum three automatic correction attempts per PR task cycle.
- One correction run per PR at a time; serialize runs.
- Deduplicate by Kilo summary comment ID and head SHA.
- Never run on stale Kilo feedback, forks, drafts, closed PRs or non-`main` PRs.
- Stop and notify the owner on test failure, stale head, protected-file request, unsupported change, timeout, SDK error or exhausted attempts.
- No auto-merge or deployment under any circumstances.

## 5. Owner setup before activation

Before any correction worker is enabled, the owner must review the implementation PR, choose and approve a model/provider and cost limit, create a dedicated API-key secret directly in GitHub Actions settings, and approve least-privilege token permissions. Never paste an API key into chat, PRs, issues, source files or workflow YAML.

## 6. Current state

- `.github/workflows/cline-kilo-correction.yml` remains paused.
- The new Kilo intake workflow is disabled by default and performs read-only verification only.
- The owner-mediated process in `docs/AI_TEAM_HANDOFF.md` remains the active correction method.
- The OpenRouter proposal workflow remains manual-only.
- PR #20 and all application code remain untouched.


## 7. Approved model and cost policy — OpenRouter free models only

The owner has selected OpenRouter with a strict free-model-only policy for the Stage B SDK worker.

- Provider ID: `openrouter`.
- Model ID: `openrouter/free` (OpenRouter's free-model router).
- The worker must not select a paid model ID, use paid fallback routing, or silently switch providers.
- If the free router is unavailable, rate-limited, or cannot provide a compatible model/tool-call response, the job must stop safely. It must not retry through a paid model.
- The worker must use a dedicated Actions secret for the OpenRouter API key. The key is required for API access even when using free models; it must never be committed or exposed to PR code, logs, artifacts, or the agent's custom tools.
- The worker remains disabled until the owner reviews the implementation, explicitly creates the secret, and separately approves activation.

OpenRouter's free router chooses from currently available free models, so the exact underlying model can change. Free model availability and quality are not guaranteed. OpenRouter currently documents free-model limits of 20 requests per minute and 50 requests per day for the free tier; failed requests may count toward the daily limit. The worker must use a low request/iteration cap and stop on rate limits rather than switch to paid inference.

For clarity, this is a zero-model-spend policy, not a promise of uninterrupted availability. No OpenRouter credits should be purchased for this worker. The model route must be validated in code and in tests so a paid model ID cannot be supplied through an environment override.
