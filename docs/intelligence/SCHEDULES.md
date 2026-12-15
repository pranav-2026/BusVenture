# BusVenture agent schedules

## Current status

**No AI agent is currently scheduled to run automatically.** Both optional agent workflows are manual-only:

| Agent | Current trigger | Workflow file |
|---|---|---|
| Weekly research agent | Manual dispatch | `.github/workflows/weekly-research.yml` |
| Autonomous coding agent | Manual dispatch | `.github/workflows/autonomous-development.yml` |

The workflows remain available; removing their schedules does not remove either feature. CI continues to run automatically on its configured push and pull-request events.

## Run an agent manually

1. Open the repository's **Actions** tab in GitHub.
2. Select **BusVenture Weekly R&D** or **BusVenture Autonomous Development**.
3. Choose **Run workflow** and confirm.

A manual run starts that workflow once. It does not create or change a recurring schedule.

## If a recurring schedule is proposed later

A schedule must be explicitly approved by the project owner. Update the relevant workflow and this document together in a reviewed pull request. GitHub Actions cron uses UTC, not India time; India is UTC+5:30.

## Safety reminders

- The research agent creates a research-report PR; it does not change application code or production.
- The coding agent may create a draft proposal PR; it does not merge or deploy.
- Keep human approval and CI requirements on `main`; keep auto-merge disabled.
- A green test run is not a substitute for reviewing each AI-generated PR.
