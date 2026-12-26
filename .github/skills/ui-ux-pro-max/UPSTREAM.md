# UI/UX Pro Max — upstream provenance

- Upstream: https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- Upstream commit pinned for this vendored copy: `05005b894a4aea3a95158811623df70d3e7ce00d`
- Upstream source directory: `.claude/skills/ui-ux-pro-max/`
- Installed for GitHub Copilot at: `.github/skills/ui-ux-pro-max/`
- License: MIT; see the adjacent `LICENSE` file.
- Included: the official `SKILL.md`, Python search/design-system scripts, all search-domain CSV datasets used by the bundled search engine, the React stack dataset, and quick-reference/pro-rules guidance.
- The upstream font-license and Phosphor icon export catalogs are not included because they are not required by the selected design-system, UX, or React workflows. The relevant curated icon guidance is included.
- Update process: review upstream changes, pin a new upstream commit, replace the vendored files as one reviewed change, preserve the license, and rerun the skill search smoke tests.

This vendored copy is a repository dependency for agent guidance. Its recommendations are advisory and never override BusVenture's own architecture, security rules, or approved product design decisions.
