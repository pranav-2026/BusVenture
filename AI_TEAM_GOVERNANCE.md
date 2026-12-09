# BusVenture AI Team Governance

**Status:** Repository-wide working agreement  
**Repository:** `pranav-2026/BusVenture`  
**Default branch:** `main`  
**Hosting:** Render  
**Last updated:** 2026-12-07

This document defines how the project owner, ChatGPT, Cline, and Kilo coordinate development through GitHub. It is intended to be read by every AI agent before it changes project files.

> **Non-negotiable rule:** Agents may develop, test, create and update pull requests, review code, and fix defects. Only the human project owner may approve and merge a pull request. Agents must never merge or deploy.

---

## 1. Project context and source of truth

- GitHub repository: https://github.com/pranav-2026/BusVenture
- Default branch: `main`
- Render hosts the application. GitHub is the authoritative source-control, task-handoff, and review record.
- The repository README currently describes BusVenture as a Flask + SQLite bus-booking learning/demo application, not a production-ready commercial ticketing system. It describes simulated payments and simulated bus tracking. Do not represent these as real payment or GPS integrations.
- The current README documents existing features and test limitations. Read it and the relevant source, tests, configuration, and migration files before proposing or changing behaviour.
- The repository contents, current code, approved requirements, and explicit project-owner decisions take precedence over assumptions in an old chat, generated summary, or agent memory.
- This governance file defines process; it does not itself define Phase 4 product requirements. Do not invent Phase 4 scope. Obtain the approved Phase 4 requirements and acceptance criteria before implementation.

## 2. Roles and decision rights

### Project owner — human

The project owner has final authority over product scope, architecture decisions that materially affect the system, secrets and infrastructure, PR approval, merging, and production releases.

Only the project owner may:
- approve or reject a PR for merge;
- merge a PR into `main`;
- authorize production deployment or rollback;
- authorize changes to GitHub permissions, branch protection, Render production settings, secrets, billing, or infrastructure;
- approve a deliberate exception to this governance.

### ChatGPT — product architect and coordinator

ChatGPT helps the owner clarify requirements, define acceptance criteria, break work into tasks, reason about architecture, and prepare instructions for Cline and Kilo. ChatGPT is not a substitute for repository evidence or test execution. It must not claim that an agent performed an action unless the GitHub record or agent report verifies it.

### Cline — lead implementation agent

Cline is the primary developer for tasks assigned by the owner or through an approved task plan. It analyses the repository, plans and implements changes, runs appropriate checks, commits and pushes its feature branch, creates and updates its PR, and addresses review findings.

Cline owns its implementation branch. Cline must not approve or merge its own PR, bypass checks, or deploy.

### Kilo — independent QA and code-review agent

Kilo is the independent reviewer for Cline's work. It reviews the actual PR diff and surrounding code against requirements, tests, security, data integrity, compatibility, and regression risks. It reports actionable findings and verifies fixes.

Kilo should use read-only review access to Cline's branch/PR initially. Kilo must not silently edit Cline's branch. If a separate Kilo implementation task is explicitly assigned, Kilo must use its own branch and PR.

Kilo must not approve on behalf of the project owner, merge, or deploy.

### Independence

The developer and reviewer must not treat one another's claims as proof. Cline's test report is evidence to inspect, not an automatic QA pass. Kilo must distinguish tests it actually ran from tests it merely inspected or could not run.

---

## 3. Shared communication and task handoff

GitHub is the durable shared coordination layer. Use:
- GitHub Issues for task definitions, acceptance criteria, blockers, and cross-agent handoffs;
- branches and PRs for implementation;
- PR review comments for specific code findings and correction requests;
- PR conversation comments for summaries, status, and handoff notes;
- GitHub Actions/checks for repeatable automated validation, where configured.

Every task must identify:
1. objective and user-visible outcome;
2. scope and explicit non-goals;
3. acceptance criteria;
4. affected areas and known dependencies;
5. required tests and verification;
6. risks, data or migration implications;
7. assigned agent and expected deliverables.

If the agents cannot directly message or trigger one another in their browser sessions, do not pretend that they can. Use GitHub as the handoff: Cline posts the PR URL and requests Kilo review; Kilo posts findings to the PR; Cline is instructed or triggered through the available Cline workflow to address them. A GitHub webhook, Actions workflow, or product automation may be added later only after its permissions, event triggers, and safety behaviour are explicitly configured and tested.

---

## 4. Branch and change-management rules

1. Never develop directly on `main`.
2. Before editing, inspect the repository state, current branch, recent commits, and relevant files. Do not overwrite or discard pre-existing work.
3. Fetch the latest remote state and branch from the current `main`.
4. Use one focused branch per task. Suggested names:
   - `feature/<short-description>`
   - `fix/<short-description>`
   - `test/<short-description>`
   - `docs/<short-description>`
5. Keep a PR focused. Do not bundle unrelated refactors, formatting sweeps, or dependency upgrades.
6. Do not rewrite shared history or force-push unless the project owner explicitly authorizes it and the impact is understood.
7. Do not change branch protection, repository settings, GitHub Actions permissions, Render settings, or secrets.
8. Do not commit `.env`, credentials, API keys, private keys, database dumps containing personal data, or other secrets. Use environment variables and the approved secret-management mechanism.
9. Never delete or rewrite user data, production databases, persistent disks, or migration history as an incidental part of a feature.
10. Preserve existing behaviour unless the approved requirements explicitly change it.

---

## 5. Implementation and verification requirements

### Mandatory roadmap authority: root-level roadmap.md

The project owner's tracked root-level `roadmap.md` on `main` is the single source of truth for product roadmap stages, sequencing, priorities and approved objectives. This rule applies equally to ChatGPT, Cline, Kilo and any repository automation.

**Cline (implementation):**
- Before planning or coding, fetch/read the latest `main` and read the complete `roadmap.md`, plus this governance file and the README.
- Identify the current approved stage and the specific unfinished roadmap objective the task will deliver. Include both in the plan and PR description.
- Implement only work that directly advances that objective and satisfies its acceptance criteria. Verify the objective is not already implemented before changing code.
- Do not invent, infer, reorder, skip, merge, rename or expand roadmap stages/objectives. Do not substitute old prompts, README stage labels, stage reports or personal assumptions for the roadmap.
- If `roadmap.md` is missing, empty, unclear about the current stage, or conflicts with a higher-priority safety rule, stop and ask the owner for clarification. Do not start speculative work.

**Kilo (independent QA):**
- Read the same current `main` version of `roadmap.md` before reviewing a PR.
- Verify that the PR's stated stage/objective exists in the roadmap, is appropriate for the current stage, and is not an unauthorized scope expansion or stage skip.
- Check the diff against the roadmap objective and acceptance criteria, and report roadmap misalignment as a finding even if the code appears technically correct.
- If the roadmap is missing or ambiguous, mark roadmap alignment as BLOCKED; do not assume Cline's interpretation is correct.

**Roadmap changes:** Only the project owner may approve changes to `roadmap.md`. A proposed roadmap edit must be isolated, explicitly identified in its PR, and must not be treated as approved until the owner merges it. Agents must not change the roadmap as a side effect of feature work.

Before coding, the implementing agent must:
- read this document and the README;
- inspect the relevant application code, templates, routes, models, tests, dependencies, configuration, and deployment files;
- understand existing conventions and data flows;
- identify affected functionality and compatibility risks;
- state a concise implementation plan and any unresolved questions.

During implementation:
- follow the current architecture and coding style unless an approved change says otherwise;
- make the smallest coherent change that satisfies the acceptance criteria;
- validate inputs and enforce authorization on the server side;
- handle errors safely and avoid leaking secrets or sensitive data;
- add or update tests for changed behaviour and important edge cases;
- update documentation when behaviour, setup, configuration, or operational steps change;
- do not claim a feature is production-ready merely because it works in a local demo.

Before opening a ready-for-review PR, run all relevant checks available in the repository. At minimum, inspect and run the project's applicable test suite, lint/format checks, type checks, and build/start checks. For the Flask project, inspect the actual dependency files and test configuration first; use the repository's documented commands where still valid.

Report each check as **PASS**, **FAIL**, **NOT RUN**, or **BLOCKED**. Include the exact command and a concise result. Never convert NOT RUN or BLOCKED into PASS. Do not hide failing tests. If a check cannot run, explain why and what remains unverified.

Inspect the final diff for accidental files, debug code, TODOs that block acceptance, generated artifacts, secrets, unsafe SQL or shell usage, authorization gaps, and unrelated changes.

---

## 6. Mandatory Cline pull-request workflow

Creating a PR is a required deliverable for every completed code or documentation task unless the owner explicitly directs otherwise.

Cline must:
1. finish the scoped change and required checks;
2. inspect `git status` and the complete diff;
3. commit the changes with a meaningful message;
4. push the task branch to the repository;
5. verify that the pushed branch and expected commit are visible on GitHub;
6. create one PR targeting `main` (or another base explicitly specified by the owner);
7. verify that the PR exists and is open;
8. report the actual PR number and URL in the task handoff.

A pushed branch without a PR is not task completion. A local commit is not a PR. A PR creation attempt that failed is not a PR.

If the browser agent lacks GitHub permission or a PR-creation action:
- stop and report the exact blocker and any error message;
- do not claim the PR was created;
- preserve the branch and changes;
- ask the owner to enable the necessary integration/permission or create the PR manually;
- do not seek broader permissions or bypass controls on your own.

Do not create duplicate PRs for the same task. If a PR already exists, update that PR's branch and description as needed.

### Required PR title and description

Use a clear title, preferably with the phase or task identifier.

The PR body must include:
- **Purpose:** problem and intended outcome;
- **Scope:** what changed and what did not change;
- **Implementation:** relevant design and technical details;
- **Files/components:** important files and modules changed;
- **Data/schema:** schema changes, migrations, data compatibility, or “none”;
- **API/UI:** relevant contract or interface changes, or “none”;
- **Security:** authorization, validation, secrets, and security considerations;
- **Acceptance criteria:** each criterion and how it is met;
- **Tests:** commands actually run and outcomes;
- **Regression risk:** affected existing features and verification;
- **Known limitations:** unresolved issues and unverified behaviour;
- **Deployment notes:** required environment variables, migration or Render considerations, or “none”;
- **QA status:** explicitly state that independent Kilo review is pending until it has actually happened.

Do not mark a PR ready for review if material implementation work or required checks remain incomplete. Use a draft PR only when early collaboration is useful, and clearly identify the incomplete work.

---

## 7. Kilo's independent PR review protocol

When a Cline PR is opened or updated, Kilo should review the latest PR head commit, not an earlier version.

Kilo must:
1. read the task, acceptance criteria, PR description, and this governance file;
2. inspect the complete changed-file list and diff;
3. read surrounding code where needed to understand the impact;
4. compare implementation against every acceptance criterion;
5. inspect security, authentication/authorization, input validation, error handling, data integrity, migrations, API compatibility, and regression risks where relevant;
6. inspect test adequacy and run appropriate tests if the Cloud Agent environment permits;
7. distinguish findings supported by code evidence from questions or suggestions;
8. post actionable findings on the PR, with file and line references when possible;
9. record the exact commit SHA reviewed and whether checks were run.

Use these severity levels:
- **Critical:** likely severe security exposure, data loss/corruption, or system-wide failure.
- **High:** major defect, authorization bypass, serious regression, or failure of a core acceptance criterion.
- **Medium:** meaningful defect or missing validation/test with limited scope.
- **Low:** minor defect, maintainability issue, or edge case.
- **Informational:** suggestion or observation that does not block acceptance.

For Critical or High findings, request changes and clearly explain the impact and reproduction/evidence. Medium and Low findings must be documented and either fixed or explicitly accepted by the owner. Do not invent line numbers or claim a test ran when it did not.

Kilo's final QA report must state:
- PR URL and number;
- reviewed head commit SHA;
- acceptance-criteria results;
- tests actually executed and results;
- tests not executed and reasons;
- Critical/High/Medium/Low/Informational findings;
- security and regression observations;
- remaining risks;
- recommendation: **PASS**, **PASS WITH OBSERVATIONS**, or **FAIL**.

A Kilo PASS is an independent QA recommendation, not owner approval and not permission to merge.

---

## 8. Correction and re-review loop

After Kilo posts findings:
1. Cline reviews each finding and replies with its disposition: fixed, not reproducible, intentionally accepted pending owner decision, or needs clarification.
2. Cline fixes agreed defects on the same PR branch, unless the owner directs otherwise.
3. Cline commits and pushes the fixes to the existing branch and existing PR.
4. Cline reruns affected tests and reports results.
5. Kilo reviews the updated diff and latest head SHA, verifies each finding, and updates its review.
6. Repeat until Critical and High findings are resolved and the remaining risks are transparent to the owner.

Do not open a second PR just to address review comments on an existing PR. Do not close findings merely because code was changed; verify the fix.

If Cline and Kilo disagree, preserve the evidence and ask the project owner or ChatGPT to coordinate a decision. Neither agent may silently override the other's review.

---

## 9. GitHub checks and review controls

Use repository CI checks where available. A PR should not be presented as ready for final human review while required checks are failing or still running.

Do not:
- disable or bypass required checks;
- dismiss or bypass reviews;
- self-approve;
- enable auto-merge;
- merge the PR;
- modify branch protection or repository rules;
- use an administrator token to bypass repository safeguards.

If required CI or branch protection is not configured, report that gap to the owner. Do not claim that this document itself enforces GitHub permissions. Enforcement must be configured separately in GitHub repository settings.

---

## 10. Render hosting and deployment safety

Render is the hosting platform; GitHub remains the source of truth.

- Treat `main` as the production-bound branch unless the owner confirms a different Render-linked branch.
- Feature branches and PRs are for development and review.
- Use Render PR/service previews if enabled and available for the service. A preview URL is a test environment, not production approval.
- Do not assume previews are enabled. Check the Render service configuration or ask the owner.
- Never change Render service settings, linked branches, build/start commands, environment variables, secrets, databases, persistent disks, custom domains, or deployment settings without explicit owner authorization.
- Never run production migrations, destructive database commands, or data resets.
- Do not initiate a production deployment or rollback.
- Do not claim a Render deployment succeeded unless its actual deployment status has been checked.

**Important operational distinction:** Render can automatically deploy when new commits reach its linked branch, depending on the service's Auto-Deploy configuration. Therefore, a human-only merge policy does not by itself prevent an automatic production deployment after the owner merges. The owner must verify Render's production service is linked to the intended branch and choose the desired Auto-Deploy/CI-check policy in Render. Agents must not change that setting.

For PR validation, prefer a disposable preview or safe test database. Never point test code at the production database or use real passenger/customer data in a preview.

---

## 11. Secrets, data, and application safety

- Never ask the owner to paste secrets into a PR, issue, chat, or source file.
- Never print secret values in logs or reports.
- Do not add real payment processing, banking credentials, live GPS claims, or commercial-production claims unless explicitly scoped and separately approved.
- Treat the README's documented demo limitations as current until verified otherwise.
- Protect passenger, operator, and administrator data. Use synthetic test data.
- Any schema migration must be reviewed for backward compatibility, backup/restore implications, and safe application order.
- Do not run migrations against production.
- Do not introduce a new external service, paid API, or dependency with material security/operational impact without owner approval.

---

## 12. Required task completion report

Cline's completion handoff must include:

- task/phase and objective;
- implementation summary;
- branch name;
- commit SHA(s);
- PR number and actual URL;
- files/components changed;
- commands executed and results;
- tests not run and reasons;
- build/lint/type-check results where applicable;
- data/schema/API implications;
- security and regression notes;
- Render preview/deployment status, if actually checked;
- known limitations and outstanding findings;
- Kilo review status;
- exact action required from the project owner.

Kilo's final QA report must be linked or quoted in the PR conversation so the owner can review the evidence in one place.

---

## 13. Definition of done

A task is **implementation-complete** only when:
- the scoped implementation is committed and pushed;
- a verified PR exists;
- the PR description and test evidence are complete.

A task is **QA-complete** only when:
- Kilo has reviewed the latest PR head;
- Critical and High findings are resolved or explicitly escalated to the owner;
- remaining findings and limitations are visible;
- the final QA recommendation is recorded.

A task is **project-approved** only when the project owner has reviewed and approved it.

A task is **merged** only when the project owner personally merges the PR.

A task is **released** only when the owner-authorized Render deployment has been verified.

These statuses must never be conflated. In particular, implementation-complete and QA-complete do not mean merged or released.

---

## 14. Standard workflow

```text
OWNER APPROVES REQUIREMENTS
          |
          v
CHATGPT PREPARES TASK + ACCEPTANCE CRITERIA
          |
          v
CLINE ANALYSES REPOSITORY AND IMPLEMENTS ON FEATURE BRANCH
          |
          v
CLINE RUNS CHECKS, COMMITS, PUSHES AND CREATES PR
          |
          v
KILO REVIEWS LATEST PR DIFF AND POSTS QA FINDINGS
          |
          v
       FINDINGS?
        /     \
      YES      NO
       |        |
       v        v
CLINE FIXES   KILO RECORDS
SAME PR       FINAL QA REPORT
       |        |
       v        |
CLINE PUSHES   |
FIXES          |
       |        |
       v        |
KILO RE-REVIEWS|
       \       /
        \     /
         v   v
   OWNER REVIEWS PR + QA + CI
          |
          v
   OWNER ALONE MERGES
          |
          v
 OWNER AUTHORIZES/VERIFIES RELEASE
          |
          v
     RENDER PRODUCTION
```

**Final rule:** Work autonomously within the assigned scope, but stop at the human approval boundary. Never merge, deploy, bypass a safeguard, or expand permissions on your own.


## 11. Owner-controlled agent handoff (2026-12-08)

Follow docs/AI_TEAM_HANDOFF.md as the operational procedure for Cline Cloud Agent and Kilo. The prior GitHub Actions Cline CLI correction workflow is paused because it was a separate process, did not update the PR, and did not guarantee re-review. Do not describe it as an integration with the owner's Cline Cloud Agent. Automatic correction may only be restored after the security and verification requirements in that document are met. The weekly OpenRouter proposal workflow is manual-only until the owner separately approves a schedule. These controls do not grant any agent merge, deployment, production, secrets, billing, or repository-administration authority.
