# State Management

> How state is managed in this project.

---

## Overview

<!--
Document your project's state management conventions here.

Questions to answer:
- What state management solution do you use?
- How is local vs global state decided?
- How do you handle server state?
- What are the patterns for derived state?
-->

State is divided into server state and local draft state. Nodes and saved
orchestrations are server state; the current chain name, selected node IDs, and
preview are local UI state.

---

## State Categories

<!-- Local state, global state, server state, URL state -->

Keep short-lived form values and reorder drafts in the page component. Promote
state only when multiple routes need to coordinate it.

---

## When to Use Global State

<!-- Criteria for promoting state to global -->

The current MVP refreshes server state after mutations. Future larger views
may adopt TanStack Query, but components must continue to use the typed API
client as the boundary.

---

## Server State

<!-- How server data is cached and synchronized -->

Do not duplicate database state in a global store or make a second local copy of
the node field contract. After save, reload the server entity and preserve a
newly returned subscription URL only in transient UI state.

---

## Common Mistakes

<!-- State management mistakes your team has made -->

(To be filled by the team)
