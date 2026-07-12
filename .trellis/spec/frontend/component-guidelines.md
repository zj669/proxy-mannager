# Component Guidelines

> How components are built in this project.

---

## Overview

<!--
Document your project's component conventions here.

Questions to answer:
- What component patterns do you use?
- How are props defined?
- How do you handle composition?
- What accessibility standards apply?
-->

Components use typed props and explicit operator labels. The current MVP keeps
the primary workflow in `App.tsx`; split a component when it owns an
independent form, data boundary, or repeated rendering pattern.

---

## Component Structure

<!-- Standard structure of a component file -->

Use function components with hooks. Keep event handlers close to the state they
update, and use stable entity IDs as list keys.

---

## Props Conventions

<!-- How props should be defined and typed -->

Props must be inferred from explicit TypeScript types. Do not pass raw API
payloads through several components without importing the shared types.

---

## Styling Patterns

<!-- How styles are applied (CSS modules, styled-components, Tailwind, etc.) -->

The MVP uses one global stylesheet with restrained panels, compact controls,
and responsive two-column layouts. Buttons for destructive actions use a clear
danger treatment; unfamiliar icon-only controls need a `title`.

---

## Accessibility

<!-- A11y requirements and patterns -->

All inputs need an accessible name or `id`/`name`. Keep keyboard focus visible,
do not encode essential state by color alone, and ensure mobile controls wrap
without overlapping.

---

## Common Mistakes

<!-- Component-related mistakes your team has made -->

Do not put API calls or untyped response casts inside repeated row markup. Keep
the API boundary in `api.ts` and render typed values from `types.ts`.
