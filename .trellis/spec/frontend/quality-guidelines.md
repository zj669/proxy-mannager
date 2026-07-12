# Quality Guidelines

> Code quality standards for frontend development.

---

## Overview

<!--
Document your project's quality standards here.

Questions to answer:
- What patterns are forbidden?
- What linting rules do you enforce?
- What are your testing requirements?
- What code review standards apply?
-->

The MVP UI must expose the complete operator loop: import a node, select and
reorder enabled nodes, save an orchestration, preview YAML, copy the public
subscription URL, and rotate a token. Loading, empty, success, and API-error
states are required.

---

## Forbidden Patterns

<!-- Patterns that should never be used and why -->

Do not put fetch calls directly in repeated JSX branches, silently hide API
errors, or claim generic Clash compatibility for a `dialer-proxy` output. Do
not allow disabled nodes to be selected for a new chain.

---

## Required Patterns

<!-- Patterns that must always be used -->

Run `npm run typecheck && npm run build`. Verify the production bundle through
Nginx and exercise the API-backed workflow in a browser or equivalent HTTP
test. Form controls must have accessible names or `id`/`name` attributes.

---

## Testing Requirements

<!-- What level of testing is expected -->

(To be filled by the team)

---

## Code Review Checklist

<!-- What reviewers should check -->

(To be filled by the team)
