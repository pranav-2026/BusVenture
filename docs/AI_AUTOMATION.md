# AI Automation and Autonomous Development

## Overview

BusVenture's existing GitHub Agentic Workflows remain the orchestration layer. The scheduled roadmap workflow runs hourly and is also dispatched immediately after a successful product PR merge. It chooses the next unfinished dependency-ready roadmap objective, coordinates specialist analysis, implements one bounded increment, tests it and opens one PR. It pauses while an active product PR awaits automated checks and reviews.

## Implementation inference: FreeAI BYOK

The roadmap workflow keeps the Copilot CLI tool harness but routes inference to FreeAI's documented OpenAI-compatible Chat Completions endpoint:

- Base URL: `https://www.freeai.com/api/v1`
- FreeAI coding route: `auto/coding:free` (pinned resolved model: `cheaperinference/nemotron-3.5-lightning-free`)
- Credential: repository Actions secret `FREEAI_API_KEY`
- Wire API: OpenAI Chat Completions
- Runtime model ID: `cheaperinference/nemotron-3.5-lightning-free` for `engine.model`, `COPILOT_MODEL` and `COPILOT_PROVIDER_WIRE_MODEL`; leave `COPILOT_PROVIDER_MODEL_ID` unset. FreeAI's `auto/coding:free` router resolved to this catalog model in the first probe.

The workflow sets `COPILOT_PROVIDER_BASE_URL`, `COPILOT_PROVIDER_API_KEY`, `COPILOT_PROVIDER_TYPE=openai`, `COPILOT_PROVIDER_WIRE_API=completions`, and disables model-catalog resolution. FreeAI's `auto/coding:free` router resolved to `cheaperinference/nemotron-3.5-lightning-free` in the first BYOK probe. GitHub Agentic Workflows model tokens reject colons, so the workflow pins that exact catalog model ID in `engine.model`, `COPILOT_MODEL` and `COPILOT_PROVIDER_WIRE_MODEL`. `COPILOT_PROVIDER_MODEL_ID` is deliberately unset so it defaults to `COPILOT_MODEL`. The `freeai/coding` alias shown in FreeAI's standalone Copilot `providers.json` example is not the model ID to use with this GH-AW proxy. Agentic Workflows keeps the real provider key in its API proxy and exposes only a dummy key to the agent process.

This removes the roadmap implementation agent dependency on the GitHub Copilot utility-model quota that caused the previous HTTP 429 failure. It does not guarantee provider capacity: FreeAI may return 429/503 when upstream model capacity is unavailable. Follow Retry-After when present and stop safely rather than switching to a paid provider.

The existing `FREEAI_API_KEY` secret is reused; never print, read or request its value. Do not add another key or change billing.

## Specialist team and conflict prevention

The roadmap workflow contains read-only specialist roles: UI/UX designer, React/TypeScript frontend engineer, Cloudflare Workers + Hono backend engineer, Neon PostgreSQL + Drizzle database engineer, QA/test engineer, and application security engineer.

The orchestrator may ask independent specialists to analyze separate concerns in parallel. Specialists return evidence, design recommendations, risks and test cases only. They do not edit files, run mutating commands, create branches or submit PRs. The main orchestrator is the sole writer and integrator. This avoids simultaneous edits and conflicting branches while retaining specialist review.

For visual work, the UI/UX specialist must provide screen hierarchy, typography, spacing/color tokens, responsive layouts, light/dark behavior, interaction states, accessibility and loading/empty/error states before frontend implementation. The goal is a polished, distinctive travel platform—not a generic AI dashboard.

## FreeAI skill analysis and usage

The official `cheaper-inference/freeai-skill` is designed for narrow delegated work: test-case drafts, second opinions on selected PR hunks, documentation examples, focused code explanations, independent bug hypotheses and repetitive refactor patterns. Its helper reads only standard input, does not scan a repository or apply edits, caps prompts at 16 KiB and outputs at 2,048 tokens, and requires a separate `FREEAI_API_KEY` in the calling agent environment. For private excerpts it requires an offline preview, an exact digest and explicit approval; it warns that some upstream providers may train on prompts.

The GitHub Agentic Workflows BYOK proxy intentionally keeps the real FreeAI key outside the agent container. The helper expects `FREEAI_API_KEY` inside the calling agent environment, so directly installing and invoking it from the sandbox would require exposing the real key and would defeat this credential-isolation control. BusVenture therefore does not run the helper inside the coding agent. Instead, it applies the skill's useful operating pattern through specialist sub-agents and the independent reviewer: narrow tasks, minimum necessary context, no secrets/personal/production data, independent hypotheses, bounded test drafts, and local verification by the orchestrator. FreeAI API itself is the implementation model; the skill's methodology improves task delegation and checking. Use the helper only in a separately isolated CI step if a future workflow can pass reviewed public/synthetic prompts without exposing the key to the agent.

## Cadence and workflow

- Idle schedule: hourly.
- Merge continuation: after a product PR merges, the trusted compiler runs on main and dispatches the next roadmap cycle only after successful compilation.
- Only one active product implementation PR is allowed at a time.
- The roadmap agent never pushes directly to main, approves, merges or deploys.
- An optional owner-triggered `/agent implement` worker remains a manual fallback.

## Reviews and quality gates

The FreeAI review workflow uses `pull_request_target`, checks out only the trusted default branch, and never executes PR-head code while holding `FREEAI_API_KEY`. It publishes two explicit check runs (`FreeAI reviewer syntax` and `FreeAI independent review`) against the exact PR head SHA. The reviewer compares the current PR head with the triggering event SHA and fails closed if the branch moved.

The trusted auto-merge gate may merge an allowlisted same-repository product PR only after all required evidence is successful:
1. Typecheck, tests and production build.
2. Dependency audit and dependency review.
3. CodeQL security analysis.
4. Kilo Code Review.
5. FreeAI independent PR review.

The Copilot reviewer is supplementary and does not block a merge when its own free inference is unavailable. The FreeAI reviewer runs from trusted `pull_request_target` events for opened, synchronized, reopened and ready-for-review PRs. It checks out only the default-branch reviewer script, fetches the PR patch through the GitHub API, never checks out or executes PR-head code, and publishes a required check against the exact PR head SHA. Its result must be successful, and Kilo Code Review must also pass. Missing, pending, failed, cancelled or skipped mandatory checks block auto-merge. Review agents cannot approve, merge or deploy.

QA correction work is limited to verified defects on the same eligible roadmap PR. No competing PR is created for corrections.

## Cost and 24/7 availability

FreeAI documents no per-minute or daily API request limits for its API, but available model capacity can vary. GitHub Actions minutes, concurrency, schedule delays, provider outages and repository limits still apply. Hourly scheduling plus immediate post-merge dispatch is the highest cadence adopted here without creating overlapping product work or wasting inference while a PR is already active. It is not a continuous 24/7 runner and no unlimited execution is promised. FreeAI states there are no per-minute or daily API request caps, but the selected upstream model can still be unavailable or return HTTP 429/503; follow `Retry-After` and do not silently switch to a paid model.

No paid model fallback, paid API, billing change, paid subscription or unexpected recurring cost is allowed.

## Governance and production boundary

The trusted merge gate may merge eligible PRs automatically after the required deterministic and independent review gates pass. Product agents cannot merge or deploy. Production deployment, production data/resource changes, live payment activation and billing changes remain explicitly approval-gated.

## Compilation

Edit the Markdown workflow sources, never generated `.lock.yml` files. The pinned compiler validates sources strictly, refreshes the generated workflow locks, runs typecheck/tests/build and dependency audit, then commits generated workflow lock files through the trusted `GH_AW_GITHUB_TOKEN`. Branch compilation must not dispatch the main-branch roadmap worker; post-merge compilation on main does.