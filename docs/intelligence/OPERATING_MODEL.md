# BusVenture intelligence operating model

## Purpose
A cloud-only, free-tier-oriented R&D and development loop around the existing Flask application. No local tools, local model, local server, production database, live payment or deployment access is provided.

## Automated workflows
- **CI**: read-only workflow permissions; compiles Python and runs pytest on GitHub-hosted runners.
- **Weekly R&D**: Sunday 08:00 IST; gathers public feeds and writes a dated research report under docs/research. Research changes are submitted through a human-review PR; no direct main push.
- **Autonomous development**: Sunday 09:00 IST; generates one bounded product/code improvement, validates it in a separate secret-free job, and opens a draft PR after tests pass.

## Product strategy
Use public bus-booking platforms such as redBus, AbhiBus and MakeMyTrip as research references for professional passenger and operator experiences. Build original BusVenture features and visual identity. Research reports must link sources and distinguish verified facts from hypotheses. Prioritize usability and end-to-end workflow quality over speculative integrations.

## Security boundaries
- Generation has model credentials and GitHub read-only permissions only. The model cannot execute code, push, create PRs, merge or deploy.
- Validation receives an untrusted patch on a fresh runner with no secrets or write token. It alone installs existing test dependencies and executes compile/pytest.
- Publishing receives only the tested patch. It independently checks file paths, size and secret-like strings, then opens a draft PR. It does not execute generated code.
- The publishing token needs contents write and pull-requests write to push a branch and open a PR. These permissions could technically permit more repository actions than the agent's intended behavior. Protect main with mandatory human review and CI, and disallow bot/admin bypass. No workflow auto-merges.
- The agent cannot edit workflows, scripts, dependencies, configuration, migrations, secrets, deployment or production files.
- No paid model fallback, new dependency, production data, real payment/refund, messaging or hardware integration.
- Scheduled GitHub Actions are best-effort and subject to quota and provider availability.

## Free-tier policy
Coding uses OpenRouter openrouter/free only. Research may use configured providers as described in its workflow, but must not switch to a paid route. If free model capacity is unavailable, coding stops. The repository owner should not enable billing, purchased credits or automatic top-up for this automation.

## Human responsibility
The owner's role is to audit proposed changes and manually merge acceptable PRs. For every PR: inspect full diff, verify exact-head CI, review tests and security invariants, reject speculative or unsupported claims, and merge only when satisfied. No automatic merge/deploy is permitted.

## Activation requirements
1. Configure OPENROUTER_API_KEY in GitHub Actions only when ready; no API key is currently assumed to exist.
2. Allow GitHub Actions to create pull requests.
3. Enable main branch rules requiring CI and human approval, with no bot bypass.
4. Resolve existing code PRs before scheduled coding can proceed.
