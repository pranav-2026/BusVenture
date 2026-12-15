# BusVenture AI Automation — Single Operating Guide

**Status:** Consolidated operating map; supervised mode only.
**Owner authority:** Only the project owner approves/merges PRs and authorizes production actions.

This is the single index for repository automation. Read it before changing workflows, agent scripts, or worker code. Detailed rules remain in the [root-level AI_TEAM_GOVERNANCE.md](../AI_TEAM_GOVERNANCE.md).

## Automation inventory

| Component | Trigger | Purpose | Current role |
|---|---|---|---|
| `.github/workflows/ci.yml` | Push/PR to main; manual | Shared Node and Python tests | Automatic CI |
| `.github/workflows/kilo-review-intake.yml` + `scripts/cline_kilo_intake.mjs` | New issue comment | Verify Kilo identity, PR eligibility and review freshness; save a short-lived manifest | Staged; disabled unless explicitly enabled; does not invoke Cline |
| `worker/cline-sdk-worker.mjs` + `worker/cline-worker.mjs` | No workflow trigger | Isolated Cline SDK correction engine and path controls | Library code only; not wired end-to-end |
| `.github/workflows/autonomous-development.yml` + `scripts/coding_agent.py` + `scripts/patch_policy.py` | Manual dispatch | Bounded OpenRouter feature proposal; validate and open draft PR | Optional, separate proposal pipeline |
| `.github/workflows/weekly-research.yml` + `scripts/research_agent.py` | Manual dispatch | Research digest and review PR | Optional, separate research pipeline |

## Removed duplicate / misleading automation

The former `.github/workflows/cline-kilo-correction.yml` was a no-op placeholder. It did not invoke the owner's Cline Cloud Agent, consume verified Kilo feedback, or correct a PR. It is removed instead of keeping a misleading duplicate.

The feature-proposal and research workflows are not duplicates: they have different goals and outputs. They remain separate optional, manual-only tools. CI remains the one shared automatic test workflow.

## Actual integration status

**The automatic Cline → Kilo → Cline correction cycle is NOT operational yet.**

Kilo reviews PRs through its GitHub App. The intake script verifies a Kilo summary and exact PR head, but the intake workflow only stores a manifest. It does not invoke the SDK worker. The worker module is not called by a trusted validation/publishing workflow. There is no automatic correction, trusted same-branch publishing, or guaranteed fresh Kilo re-review.

Do not enable `CLINE_KILO_INTAKE_ENABLED` or `CLINE_WORKER_ENABLED` independently. Enabling intake alone creates an unused artifact; enabling the worker alone does not create a safe event-to-publish pipeline.

## Approved process today

1. Cline Cloud Agent implements an owner-approved task on one feature branch and opens one PR.
2. GitHub CI runs automatically.
3. Kilo independently reviews the latest PR head.
4. The owner-mediated Cline Cloud Agent session fixes valid findings on the same PR branch.
5. Kilo reviews the updated head.
6. The owner reviews the full diff, CI and latest Kilo result, then alone approves and merges.
7. Production deployment, database, secrets and permission changes require separate explicit owner approval.

## Requirements for the one future correction orchestrator

Build one workflow, not multiple partial correction workflows. It must:
- accept only a newly completed, verified Kilo summary from the exact Kilo GitHub App identity;
- reject forks, drafts, closed PRs, non-main targets, bot-authored PRs, stale summaries and duplicate comment/head pairs;
- serialize by PR and cap correction attempts at three;
- pass only the verified summary, exact head SHA and PR changed-file allowlist to the SDK worker;
- use OpenRouter `openrouter/free` only, with no paid fallback;
- keep GitHub write credentials and all production credentials out of the model process;
- deny shell, editor/write, browser, web, MCP, subagent and arbitrary network tools;
- validate patches and run tests in a separate job without the model key;
- re-check the PR head immediately before publishing and push only a normal commit to the same branch;
- never force-push, approve, merge, enable auto-merge, deploy, or change production/secrets/permissions;
- stop on failure, uncertainty, timeout, test failure, stale head or exhausted attempts;
- wait for a fresh Kilo review of the new head before another correction.

Keep the orchestrator disabled until the owner reviews the implementation, configures a dedicated OpenRouter secret and least-privilege permissions, and separately authorizes activation.

## Change-control

- Keep CI as the single shared automatic test workflow.
- Keep feature proposals and research as separate optional manual tools.
- Do not add overlapping workflows for intake, correction, validation or publishing.
- Update this catalog whenever a workflow is added, removed, renamed or changes trigger/permissions.
- No agent/workflow may approve, merge, auto-merge, deploy or modify production.
