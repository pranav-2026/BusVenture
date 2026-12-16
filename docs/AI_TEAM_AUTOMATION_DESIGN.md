# BusVenture Cline–Kilo Correction Orchestrator Design

**Status:** Worker library exists; end-to-end orchestration is not implemented or enabled.
**Canonical operating map:** [AI Automation](AI_AUTOMATION.md)

## Target supervised flow

1. Cline implements and opens/updates a PR.
2. Kilo's GitHub App reviews the latest PR head.
3. One trusted Actions orchestrator verifies the Kilo bot identity, summary marker, PR eligibility and freshness against the current head SHA.
4. The orchestrator deduplicates by PR/comment/head and serializes work per PR.
5. A short-lived Cline SDK worker receives only the verified summary and files changed in that PR.
6. The worker proposes a patch in an isolated workspace. It has no GitHub write token, production credentials, shell, browser, web, MCP or arbitrary network access.
7. A separate trusted job validates the patch and runs tests without the model key.
8. A publisher re-checks the exact PR head and pushes one normal commit to the same branch using narrowly scoped credentials.
9. Kilo reviews the new head. Another correction is allowed only after that fresh review.
10. The owner alone approves and merges.

## Existing building blocks

- `scripts/cline_kilo_intake.mjs` and tests: validate Kilo event identity, marker, eligibility and freshness.
- `.github/workflows/kilo-review-intake.yml`: stores a verified manifest only; it does not call the worker.
- `worker/cline-sdk-worker.mjs`: isolated SDK worker implementation; no Actions workflow currently invokes it.
- `worker/cline-worker.mjs`: shared path and file authorization helpers.
- `scripts/patch_policy.py`: trusted patch validation used by the separate feature-proposal pipeline; not yet proven as the correction worker's publisher gate.
- `ci.yml`: shared Node/Python CI.

These are components, not a completed integration.

## Required controls

- Maximum three correction attempts per PR cycle; one run per PR; deduplicate comment ID + head SHA.
- Reject forks, drafts, closed PRs, non-main targets, bot-authored PRs and stale feedback.
- OpenRouter `openrouter/free` only; stop on limits/errors; no paid fallback.
- Keep model key only in the worker process. Keep GitHub write token only in a separate trusted publisher job.
- No model access to secrets, deployment configuration, production data, unrestricted tools or arbitrary network.
- Patch paths restricted to files already changed in the PR; reject protected files, traversal and symlinks.
- Run patch validation and tests in a separate job with no model key or write token.
- Re-check PR head before publish; never force-push.
- Never approve, merge, enable auto-merge, deploy, or change production, secrets or repository permissions.
- Stop and notify owner on any failure, uncertainty, timeout, test failure, stale head or exhausted attempts.

## Activation gate

Do not enable `CLINE_KILO_INTAKE_ENABLED` or `CLINE_WORKER_ENABLED` independently. Activation requires one complete implementation PR, security review against the actual pinned SDK, end-to-end tests using a disposable test PR, least-privilege secret/token setup, and explicit owner approval. Until then, use the manual handoff in [AI Automation](AI_AUTOMATION.md).
