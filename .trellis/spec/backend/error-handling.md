# Error Handling

> How errors are handled in this project.

---

## Overview

<!--
Document your project's error handling conventions here.

Questions to answer:
- What error types do you define?
- How are errors propagated?
- How are errors logged?
- How are errors returned to clients?
-->

Domain rules raise `DomainError` from `app.core.errors`. FastAPI translates it
to a stable JSON envelope. Pydantic request failures use the same top-level
`error` shape with `code: validation_error` and field-level details.

---

## Error Types

<!-- Custom error classes/types -->

`DomainError(code, message, status_code=400, field=None)` is the shared domain
error. Use stable codes rather than matching user-facing message text in tests.
Examples include `invalid_scheme`, `invalid_uuid`, `invalid_port`,
`missing_reality_public_key`, `unsupported_network`, `unknown_node`,
`disabled_node`, `node_in_use`, and `invalid_subscription_token`.

---

## Error Handling Patterns

<!-- Try-catch patterns, error propagation -->

Raise domain errors at the boundary where the invariant is known. Routers
should not catch and rewrap domain errors. Database mutations must be rolled
back before recovering from an `IntegrityError`.

---

## API Error Responses

<!-- Standard error response format -->

Errors have this shape:

```json
{
  "error": {
    "code": "invalid_port",
    "message": "端口必须在 1 到 65535 之间",
    "field": "port"
  }
}
```

Request validation may add `details: [{"field": "uri", "message": "..."}]`.

---

## Common Mistakes

<!-- Error handling mistakes your team has made -->

Never return a traceback, raw SQL error, source VLESS URI, UUID/password
material, or subscription token in an API error. Do not convert unknown node
IDs into an empty chain; return `unknown_node` or a 404 response.
