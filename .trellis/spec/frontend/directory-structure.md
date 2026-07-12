# Directory Structure

> How frontend code is organized in this project.

---

## Overview

<!--
Document your project's frontend directory structure here.

Questions to answer:
- Where do components live?
- How are features/modules organized?
- Where are shared utilities?
- How are assets organized?
-->

The frontend is a Vite React TypeScript app under `frontend/src`. The MVP keeps
the page small and uses feature-oriented modules: `App.tsx` owns the operator
workflow, `api.ts` is the typed HTTP boundary, `types.ts` owns shared response
contracts, and `styles.css` owns the visual system.

---

## Directory Layout

```
<!-- Replace with your actual structure -->
src/
├── ...
└── ...
```

---

## Module Organization

<!-- How should new features be organized? -->

```text
frontend/
├── src/
│   ├── App.tsx
│   ├── api.ts
│   ├── main.tsx
│   ├── styles.css
│   └── types.ts
├── Dockerfile
└── nginx.conf
```

---

## Naming Conventions

<!-- File and folder naming rules -->

Keep server communication in `api.ts`; components consume typed functions and
must not construct endpoint URLs in multiple places. Shared backend response
shapes belong in `types.ts`. Use PascalCase for React components and camelCase
for functions and state.

---

## Examples

<!-- Link to well-organized modules as examples -->

The operator page is the current reference: it uses the typed API client for
nodes, orchestrations, previews, and token rotation, and keeps only draft node
order in local component state.
