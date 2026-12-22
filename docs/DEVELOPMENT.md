# Development Guide

## Requirements
- Node.js 22 or newer
- npm 10 or newer
- Git and a GitHub account

## Start the web app
```sh
npm ci
npm run dev
```
Open the local URL printed by Vite. Use `npm install` only when intentionally changing dependencies, then commit the updated lockfile.

## Validate changes
```sh
npm run typecheck
npm test
npm run build
```

## Environment variables
Copy `.env.example` to `.env` when local configuration is needed. Never commit real secrets. The initial foundation screen does not require external credentials.

## Dependency policy
Direct dependency versions are pinned exactly in `package.json`. GitHub Actions creates and commits the initial `package-lock.json` on the foundation branch, then uses `npm ci` for subsequent validation. Dependency changes must update both manifest and lockfile. Do not use floating version ranges for direct dependencies without review.
