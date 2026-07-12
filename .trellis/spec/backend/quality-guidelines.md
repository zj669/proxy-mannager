# Quality Guidelines

> Code quality standards for backend development.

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

Backend code is typed Python and uses small services with explicit Pydantic
schemas at HTTP boundaries. URI parsing and Mihomo compilation are pure and
must be covered without a live server. Do not add arbitrary shell execution or
remote deployment behavior to this MVP.

---

## Forbidden Patterns

<!-- Patterns that should never be used and why -->

Do not manually split VLESS URIs, mutate stored nodes while rendering YAML, log
raw share links or bearer tokens, or return `relay` strategy groups for a
Mihomo `dialer-proxy` chain. Do not bypass validation with `Any` at API
boundaries.

---

## Required Patterns

<!-- Patterns that must always be used -->

Every new domain service needs a focused unit test. Cross-layer changes need an
API test that proves storage -> service -> response -> subscription output.
Generated YAML must be parsed in tests and every `dialer-proxy` value must
reference an emitted alias.

---

## Testing Requirements

<!-- What level of testing is expected -->

Before review, run `backend/.venv/bin/python -m pytest -q`,
`backend/.venv/bin/python -m compileall -q app`, and
`frontend` `npm run typecheck && npm run build`. For delivery, build and start
the Docker Compose stack and verify `/api/health`, `/`, node import, chain
creation, and the public `.yaml` endpoint.

---

## Code Review Checklist

<!-- What reviewers should check -->

(To be filled by the team)
