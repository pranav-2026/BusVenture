# BusVenture intelligence operating model

## Purpose
A cloud-only, free-tier-oriented R&D and development loop around the existing Flask application. No local tools, local model, local server, production database, live payment or deployment access is provided.

## Automated workflows
- **CI**: read-only workflow permissions; compiles Python and runs pytest on GitHub-hosted runners.
- **Weekly R&D**: Sunday 08:00 India time; gathers public feeds and writes a dated research report under docs/research. Research changes are submitted through a human-review PR; no direct main push.
- **Autonomous development**: Sunday 09:00 India time; generates one bounded CSS/documentation improvement only, validates it in a separate secret-free job, and opens a draft PR after tests pass.
- To change either schedule, edit the relevant cron line in the workflow file. See [SCHEDULES.md](SCHEDULES.md) for step-by-step instructions. Cron values are UTC.

## Product strategy
Use public bus-booking platforms such as redBus, AbhiBus and MakeMyTrip as research references for professional passenger and operator experiences. Build original BusVenture features and visual identity. Research reports must link sources and distinguish verified facts from hypotheses. Prioritize usability and end-to-end workflow quality over speculative integrations.

## Security boundaries
- Generation has the OpenRouter key and GitHub read-only permissions only. The model cannot execute code, push, create PRs, merge or deploy.
- Validation receives an untrusted patch on a fresh runner with no repository secrets or write token. It alone installs existing test dependencies and executes compile/pytest.
- Publishing receives only the tested patch. It reruns the same trusted validator for strict file paths, count, line count, size, UTF-8, binary/symlink rejection and broader common secret patterns, then opens a draft PR. It does not execute generated application code.
- The publishing token needs contents write and pull-requests write to push a branch and open a PR. These permissions could technically permit more repository actions than intended. The active main ruleset requires human approval and CI and has no bypass actors. No workflow auto-merges.
- The agent can write only static CSS under app/static/css/ and ordinary docs/*.md or docs/*.txt files. It cannot edit application logic, templates, JavaScript, tests, workflows, scripts, dependencies, configuration, migrations, secrets, deployment or production files.
- No paid model fallback, new dependency, production data, real payment/refund, messaging or hardware integration.
- Scheduled GitHub Actions are best-effort and subject to quota and provider availability.

## Free-tier policy
Coding and weekly research use OpenRouter's `openrouter/free` route. Coding has no Gemini fallback. Research writes a source digest if OpenRouter analysis is unavailable. Do not enable billing, purchased credits or automatic top-up for this automation.

## Human responsibility
The owner's role is to audit proposed changes and manually merge acceptable PRs. For every PR: inspect full diff, verify exact-head CI, review tests and security invariants, reject speculative or unsupported claims, and merge only when satisfied. No automatic merge/deploy is permitted.

## Activation requirements
1. Keep the `OPENROUTER_API_KEY` configured as a GitHub Actions repository secret; never put its value in code or chat.
2. Allow GitHub Actions to create pull requests.
3. Keep the active main ruleset requiring CI and human approval, with no bypass actors.
4. Resolve existing code PRs before expecting scheduled coding to proceed.
