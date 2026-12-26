# BusVenture — GitHub Copilot workspace instructions

These instructions supplement `AGENTS.md`. They do not replace the repository's architecture, security, governance, or approved design decisions.

## UI/UX skill

For any task that changes a screen, component, visual style, layout, typography, color, motion, navigation, interaction, chart, or accessibility behavior, first read:

` .github/skills/ui-ux-pro-max/SKILL.md `

The skill is vendored in this repository under its upstream MIT license and is discoverable by GitHub Copilot through `.github/skills/*/SKILL.md`.

Use its local search engine from the repository root:

```bash
python3 .github/skills/ui-ux-pro-max/scripts/search.py "bus booking travel platform responsive React professional" --design-system -p "BusVenture"
python3 .github/skills/ui-ux-pro-max/scripts/search.py "keyboard focus form validation" --domain ux
python3 .github/skills/ui-ux-pro-max/scripts/search.py "responsive components performance" --stack react
```

Choose only searches relevant to the change. Do not claim a search succeeded unless its output was actually inspected. For a focused UI fix, prefer a specific `--domain` search followed by `--stack react`; for a new page or system-wide redesign, generate the design system first. Read `references/quick-reference.md` and `references/pro-rules.md` when the skill directs you to do so.

## BusVenture design constraints

- Product: trustworthy, premium bus discovery, passenger booking and operator-management platform.
- Preserve the approved direction: restrained red brand accents, deep-ink dark surfaces, clean light surfaces, polished light/dark theme support.
- Prefer clear hierarchy, intentional whitespace, strong typography, purposeful imagery and restrained motion over generic AI-dashboard templates, excessive glass effects or decorative gradients.
- Inspect the existing routes, component library, CSS/theme tokens, wireframes and real loading/empty/error states before changing anything.
- Extend the existing design tokens and component patterns; do not introduce a parallel design system or alter business logic to achieve a visual effect.
- Implement responsive mobile/tablet/desktop behavior, semantic HTML, keyboard access, visible focus, WCAG AA contrast, touch-friendly controls and reduced-motion support.
- Verify all affected states: default, hover, focus, active, disabled, loading, empty, error and success as applicable.

## Agent coordination

The UI/UX specialist provides evidence-based design recommendations and acceptance criteria only. The frontend specialist checks React/TypeScript implementation details. The primary implementation agent remains the sole writer and reconciles both analyses. Do not ask multiple agents to edit the same files or create competing pull requests.
