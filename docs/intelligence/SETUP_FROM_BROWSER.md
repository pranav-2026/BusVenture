# Browser-only setup (no local development)

1. Sign in to GitHub in your browser and create a **Public** repository named `BusVenture` (or your preferred name). Do not add a README, license, or `.gitignore` during creation because these files already exist.
2. Upload the contents of this project folder to the repository root using GitHub's web upload interface. Preserve the `app/`, `tests/`, `.github/`, `scripts/`, `docs/` folders and all existing files. Do not upload `.env`, database files, user uploads, or secrets.
3. Open **Actions** and enable workflows if GitHub asks. The `BusVenture CI` workflow should run automatically after the first push to `main`.
4. Open **Settings → Secrets and variables → Actions → New repository secret**. Add `OPENROUTER_API_KEY` and `GEMINI_API_KEY`. Get keys from the providers' official dashboards. Do not paste keys into source files, issues, commits, or chat.
5. Open **Actions → BusVenture Weekly R&D → Run workflow** to test it immediately. The scheduled run is every Sunday at 02:30 UTC (08:00 IST).
6. After the first successful CI run, open **Settings → Rules → Rulesets** (or Branches, depending on GitHub UI) and require the CI check for `main`. Keep direct pushes restricted if possible.

## If you want strict zero spend

Do not add a payment method to either AI provider. Use only models explicitly marked free. If the free quota is exhausted, the report workflow produces a source-only digest. Do not configure a paid model or paid fallback.

## What you should expect

The R&D workflow commits one Markdown report per run. It does not modify the Flask application or deploy it. The CI workflow may reveal existing test failures; those are baseline findings, not permission to rewrite the app automatically.
