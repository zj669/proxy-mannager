# Type Safety

> Type safety patterns in this project.

---

## Overview

<!--
Document your project's type safety conventions here.

Questions to answer:
- What type system do you use?
- How are types organized?
- What validation library do you use?
- How do you handle type inference?
-->

The frontend uses TypeScript `strict` mode. Backend response contracts are
declared in `src/types.ts`; API functions return those types instead of
`unknown` or untyped JSON. Optional fields such as `subscription_url` are
represented explicitly as `string | null`.

---

## Type Organization

<!-- Where types are defined, shared types vs local types -->

Shared API entities (`ProxyNode`, `Orchestration`, `Preview`, and `ApiError`)
belong in `src/types.ts`. Component-only state types may stay next to the
component. Do not duplicate the same response shape in a component.

---

## Validation

<!-- Runtime validation patterns (Zod, Yup, io-ts, etc.) -->

Runtime response failures are normalized in `api.ts` from the backend
`{"error": {"code", "message", ...}}` envelope. UI code displays the typed
message and does not cast arbitrary response fields.

---

## Common Patterns

<!-- Type utilities, generics, type guards -->

Keep API helpers generic but typed:

```ts
const api = async <T>(path: string, init?: RequestInit): Promise<T> => {
  // parse the shared error envelope, then return the endpoint's T
};
```

The UI may use a narrow type assertion only at the `response.json()` boundary
owned by `api.ts`, never throughout render code.

---

## Forbidden Patterns

<!-- any, type assertions, etc. -->

Do not use `any`, `declare module` shims, or repeated inline casts in JSX. Run
`npm run typecheck` before building and keep form elements associated with
`id`/`name` attributes for accessible browser validation.
