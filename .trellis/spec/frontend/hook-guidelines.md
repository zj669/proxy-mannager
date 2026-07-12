# Hook Guidelines

> How hooks are used in this project.

---

## Overview

<!--
Document your project's hook conventions here.

Questions to answer:
- What custom hooks do you have?
- How do you handle data fetching?
- What are the naming conventions?
- How do you share stateful logic?
-->

The MVP uses React built-in hooks. Introduce a custom hook only when it owns a
reusable server-state or interaction lifecycle, not to wrap a single trivial
setter.

---

## Custom Hook Patterns

<!-- How to create and structure custom hooks -->

Name custom hooks `use*`. Keep effect dependencies explicit and cancel or
ignore stale requests if a future view starts concurrent loads.

---

## Data Fetching

<!-- How data fetching is handled (React Query, SWR, etc.) -->

Server calls go through the typed functions in `api.ts`. The current page uses
one refresh operation for nodes and orchestrations and stores only the draft
chain order locally.

---

## Naming Conventions

<!-- Hook naming rules (use*, etc.) -->

Use `useState` for local form/editor state and `useEffect` for initial API
loading. Do not create a global store until two unrelated routes need the same
mutable state.

---

## Common Mistakes

<!-- Hook-related mistakes your team has made -->

Avoid effects that duplicate derived state, fetch directly from JSX callbacks,
or omit a dependency to silence a linter.
