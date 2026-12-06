# BusVenture agent schedules

You can change the run times by editing one cron line in the matching GitHub Actions workflow. You do not need to edit Python code or add another API key.

## Current schedules

| Agent | Current run time (India) | Workflow file | Cron line |
|---|---:|---|---|
| Weekly research agent | Sunday, 08:00 | `.github/workflows/weekly-research.yml` | `30 2 * * 0` |
| Autonomous coding agent | Sunday, 09:00 | `.github/workflows/autonomous-development.yml` | `30 3 * * 0` |

## How to change a time

1. Open the workflow file listed above in GitHub.
2. Click the pencil (Edit) button.
3. Find the `cron:` line under `schedule:`.
4. Replace only the cron value, save the change on a branch, and merge that change after review.

**Important:** GitHub Actions cron uses UTC, not India time. India is UTC+5:30. GitHub does not support putting `Asia/Kolkata` directly in the cron expression.

Examples:

| Desired India time | Cron value |
|---|---|
| Every day at 09:00 | `30 3 * * *` |
| Every day at 18:00 | `30 12 * * *` |
| Every Sunday at 07:00 | `30 1 * * 0` |
| Every Sunday at 10:00 | `30 4 * * 0` |

Cron format is `minute hour day-of-month month day-of-week`. In day-of-week, `0` means Sunday. The schedule takes effect only after the workflow-file change reaches the default branch (`main`). Scheduled runs are best-effort and may start later than the exact minute.

## Manual run

Both workflows also have a **Run workflow** option in the GitHub Actions tab. This starts a run immediately; it does not change the saved weekly schedule.

## Safety reminders

- The coding agent creates a draft pull request; it does not merge or deploy.
- The coding agent pauses when another non-research code PR is already open.
- Keep the required human approval and CI rules on `main`; keep auto-merge disabled.
- A green test run is not a substitute for reviewing each AI-generated PR.
