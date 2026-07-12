# Implementation Plan

## Phase A: Bootstrap and contracts

- [x] Create the backend Python package, dependency lock/requirements, and
  settings for SQLite, API prefix, and CORS/development mode.
- [x] Create the React/Vite TypeScript package, typed API client, and production
  build configuration.
- [x] Add Dockerfiles, Compose, Nginx proxy configuration, persistent data
  directory, and README startup instructions.
- [x] Add a backend `/api/health` endpoint and a frontend shell that can verify
  the container wiring.

## Phase B: Backend domain and persistence

- [x] Add SQLAlchemy models for `ProxyNode`, `Orchestration`, and the ordered
  orchestration-node association.
- [x] Add database initialization and an initial Alembic migration (or an
  explicitly documented metadata bootstrap if migrations are not yet needed).
- [x] Implement structured VLESS URI parsing and canonical identity hashing.
- [x] Implement validation errors and a consistent JSON error envelope.
- [x] Implement node repository/service operations, duplicate imports,
  enable/disable, conflict-safe deletion, and detail redaction.
- [x] Implement orchestration repository/service operations and transactionally
  replace ordered node memberships.

## Phase C: Mihomo compiler and API

- [x] Implement VLESS-to-Mihomo proxy mapping, including Reality and TCP
  fields from the supplied URI shape.
- [x] Implement chain alias generation and `dialer-proxy` links according to
  the client-entry-to-exit ordering contract.
- [x] Implement strategy group and `MATCH` rule generation.
- [x] Implement YAML serialization with stable ordering and safe scalar
  handling.
- [x] Implement orchestration preview and public tokenized subscription
  endpoints.
- [x] Implement token creation, hash lookup, rotation, and revocation.

## Phase D: Web UI

- [x] Build the Nodes page with import, list, detail, enable/disable, and
  delete-conflict feedback.
- [x] Build the Orchestrations page with node ordering,
  validation, save, and delete.
- [x] Build the subscription preview panel with YAML copy/download, URL copy,
  and token rotation.
- [x] Add loading, empty, validation-error, API-error, and success states.
- [x] Keep UI labels explicit that the generated format targets Mihomo/Clash
  Meta multi-hop support.

## Phase E: Verification and delivery

- [x] Add parser tests for the supplied VLESS Reality/TCP URI, URL decoding,
  missing required fields, unsupported schemes, invalid UUIDs, and invalid
  ports.
- [x] Add persistence/service tests for duplicate import, disabled nodes,
  ordered memberships, node deletion conflicts, and token rotation.
- [x] Add compiler tests for one-hop, two-hop, and three-hop chains, alias
  collision prevention, correct `dialer-proxy` direction, Reality fields, and
  YAML parseability.
- [x] Add API tests for CRUD, conflict/error responses, preview, and public
  subscription retrieval.
- [x] Run frontend type-check/build and backend test/compile commands.
- [x] Build and start the Docker Compose stack and verify health, UI loading,
  import, chain save, preview, and public subscription fetch.
- [x] Update project specs with the established backend/frontend conventions.
- [ ] Run the final Trellis quality check, review the diff, and commit the
  implementation.

## Validation Commands

Expected commands after bootstrap:

```bash
docker compose up --build -d
docker compose ps
docker compose logs --no-color backend

cd backend && pytest
cd frontend && npm run typecheck && npm run build
```

The exact lint command will be recorded after the chosen tooling is installed.

## Risk Gates

- Do not start implementation until the task has `prd.md`, `design.md`, and
  this `implement.md`, and the task is activated.
- Before changing the compiler, verify the official Mihomo `dialer-proxy`
  contract and keep the generated sample in a regression test.
- Before exposing the public subscription endpoint, verify raw tokens are not
  logged and that rotation invalidates the old token.
- Before delivery, run the YAML through a parser and verify that every
  `dialer-proxy` value points to an emitted proxy alias.
