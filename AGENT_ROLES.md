# BusVenture AI Team and Workflow Roles

## Coordination model

BusVenture uses one autonomous roadmap orchestrator with focused specialist sub-agents. The specialists run read-only analysis; the orchestrator is the sole writer, integrates their findings, implements one vertical slice, runs checks and opens one PR. This prevents simultaneous edits to shared files and conflicting branches.

All five agent workflows use the Copilot CLI only as the GitHub Agentic Workflows harness and FreeAI BYOK for inference. Each workflow disables model-catalogue resolution and pins the engine model and provider wire model to `cheaperinference/nemotron-3.5-lightning-free`, the exact FreeAI catalogue ID accepted by the strict Copilot CLI model guard. Do not configure FreeAI Auto router IDs as the GH-AW model; the CLI may substitute them and the runtime guard rejects silent substitution. The FreeAI-powered Agentic Workflow reviewer and Kilo Code Review provide the two independent review signals. These roles share configured free-tier services; they are not separate subscriptions or guaranteed independent capacity pools.

## Specialist roles

| Role | Responsibility | Write authority |
|---|---|---|
| Product planner / orchestrator | Select the next dependency-ready roadmap item, define acceptance criteria, coordinate specialists, implement and integrate one complete vertical slice. | Sole product writer; PR safe output only. |
| UI/UX designer | Create high-fidelity, product-specific screen briefs and design tokens: restrained red brand accent, deep ink/dark and clean light themes, typography, spacing, responsive layouts, interaction states, accessibility and travel-specific visual hierarchy. | Read-only analysis. |
| Frontend engineer | React/TypeScript component architecture, client state, responsive behavior, accessibility and frontend tests. | Read-only analysis. |
| Backend engineer | Cloudflare Workers + Hono routes, validation, authz, service boundaries, idempotency and API tests. | Read-only analysis. |
| Database engineer | Neon PostgreSQL, Drizzle schema, versioned migrations, constraints, indexes, transaction design and data integrity. | Read-only analysis. |
| QA engineer | Unit/integration/e2e test strategy, regression cases, concurrency tests, build/typecheck and measurable acceptance criteria. | Read-only analysis. |
| Security engineer | Threat modeling, authentication, role/tenant isolation, input validation, privacy, secrets, rate limits and security tests. | Read-only analysis. |

Specialists may be invoked in parallel for non-overlapping analysis. Their assigned role is analysis-only; they must not edit files, run mutating commands, create branches or submit PRs. Copilot sub-agents inherit the parent workflow's tool and sandbox policy rather than receiving an independent OS-enforced read-only sandbox. The orchestrator is the only role assigned to write code, resolves conflicting recommendations and applies all changes in one coherent implementation.

## Automation and review roles

### Autonomous roadmap developer
- Runs hourly and is also dispatched after a successful product PR merge.
- Selects the earliest incomplete, dependency-ready objective; checks implementation evidence; delivers one bounded vertical slice.
- Uses FreeAI BYOK for all model inference; no paid fallback or GitHub-hosted Copilot model inference.
- Opens one [roadmap-agent] PR and pauses competing product work while it is open.

### Independent reviewers
- **FreeAI reviewer:** read-only patch review; posts evidence-backed findings and a CLEAR/BLOCK verdict.
- **Kilo Code Review:** independent mandatory review gate.
- **FreeAI reviewer:** mandatory independent pull-request review. It must retrieve the actual PR diff/files through read-only GitHub MCP pull-request and repository tools (shell and CLI proxy disabled) and submit a COMMENT review on the exact head SHA with the `BUSVENTURE_FREEAI_REVIEW_V1` marker and an explicit `VERDICT: CLEAR` or `VERDICT: BLOCK` line. The workflow uses the PR's current prompt only for same-repository PRs; fork PRs are excluded; the reviewer agent has `pull-requests: read`, while the isolated safe-output job receives `pull-requests: write` solely to submit the COMMENT review using `secrets.GITHUB_TOKEN`; a successful run without that review does not satisfy the merge gate. Kilo is the second independent review gate.
- Reviewers do not edit code, approve, merge or deploy.

### QA correction worker
- Verifies concrete review findings and failed checks.
- Fixes only confirmed issues on the same eligible roadmap PR, adds regression tests and reruns CI.
- Cannot create a competing PR, approve, merge or deploy.

### Deterministic CI and security
- Typecheck, automated tests, production build, npm dependency audit, dependency review and CodeQL.
- Missing, pending, failed, cancelled or skipped mandatory checks block auto-merge.

### Trusted merge gate
- May automatically merge allowlisted same-repository agent PRs only after CI, dependency audit, CodeQL, Kilo and FreeAI independent review gates pass.
- Uses a head-SHA check and fails closed on missing evidence.
- Does not deploy, access production resources or enable billing.

### Production boundary
Production deployment, live payment activation, billing changes and production data/resource mutations remain explicitly approval-gated.

## Execution cadence and limits

- Roadmap idle cadence: hourly.
- After a successful product PR merge: compiler validates and then dispatches the next roadmap cycle.
- A single active product PR prevents competing implementation work.
- GitHub Actions concurrency, repository quotas, provider model capacity and temporary outages still apply. FreeAI documents no per-minute/daily API request cap, but no free service guarantees continuous 24/7 inference.
- No paid API, paid model fallback, paid subscription or billing enablement is permitted.