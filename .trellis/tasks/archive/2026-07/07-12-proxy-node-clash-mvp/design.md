# Technical Design

## Scope

This task builds a new control-plane application with a FastAPI backend and a
React/Vite frontend. The first release stores VLESS nodes, compiles ordered
Mihomo multi-hop chains, and serves tokenized YAML subscriptions. It does not
install or run a proxy core on remote servers.

The target format is Clash Meta/Mihomo YAML. Mihomo documents `dialer-proxy`
as a proxy-level field whose value can reference another proxy or strategy
group; its example shows one proxy reaching another through `dialer-proxy`.
The older `relay` strategy is deprecated in favor of `dialer-proxy`.

References:

- https://wiki.metacubex.one/config/proxies/dialer-proxy/
- https://wiki.metacubex.one/config/proxies/vless/
- https://wiki.metacubex.one/config/proxy-groups/

## Architecture

```text
Browser
  -> React/Vite Web UI
  -> same-origin /api/* and /subscriptions/*
  -> FastAPI routers
  -> application services
  -> SQLAlchemy repositories
  -> SQLite database

FastAPI subscription renderer
  -> orchestration validation
  -> chain-specific proxy aliases
  -> Mihomo YAML document
```

The frontend is served by Nginx in production. Nginx proxies `/api/` and
`/subscriptions/` to the backend, so the browser uses one origin and the
backend does not need permissive production CORS settings.

## Backend Boundaries

```text
backend/app/
├── main.py                 # FastAPI app and lifespan
├── api/                    # HTTP routers and response schemas
├── core/                   # settings, database, errors, logging
├── models/                 # SQLAlchemy ORM models
├── repositories/           # persistence operations
├── services/               # parser, orchestration, subscription compiler
└── tests/                  # unit and API tests
```

The API layer validates request shape with Pydantic and delegates domain
rules to services. URI parsing and YAML compilation are pure services so they
can be tested without a database or HTTP client.

## Data Model

### `proxy_nodes`

- `id`: UUID primary key.
- `name`: operator-facing display name.
- `protocol`: currently `vless`.
- `server`: hostname or IP.
- `port`: integer from 1 through 65535.
- `uuid`: VLESS user UUID.
- `encryption`: nullable string, defaulting to the parsed value.
- `security`: nullable string, currently `reality` is supported.
- `flow`: nullable string.
- `network`: nullable string, currently `tcp` is supported.
- `sni`: nullable string.
- `public_key`: nullable Reality public key from `pbk`.
- `short_id`: nullable Reality short ID from `sid`.
- `client_fingerprint`: nullable value from `fp`.
- `extra_params`: JSON object containing supported-but-not-modeled or unknown
  query parameters for forward compatibility.
- `source_uri`: original share link, stored server-side and excluded from
  normal list responses.
- `source_hash`: SHA-256 fingerprint of the canonical node identity, unique.
- `enabled`: boolean, default true.
- `created_at` and `updated_at`: timezone-aware timestamps.

The canonical identity excludes the URI fragment name and sorts query keys.
It includes scheme, UUID, server, port, and normalized query values. This
prevents the same node with a different display fragment from being inserted
twice.

### `orchestrations`

- `id`: UUID primary key.
- `name`: operator-facing chain name.
- `description`: nullable text.
- `subscription_token_hash`: SHA-256 hash of the public subscription token.
- `token_hint`: short non-secret hint for the UI.
- `created_at` and `updated_at`.

### `orchestration_nodes`

- `orchestration_id` and `node_id`: foreign keys.
- `position`: zero-based integer, unique within one orchestration.

The stored order is client entry -> relay nodes -> exit. The association table
is preferable to a JSON list because it enforces foreign keys and makes future
metadata per hop possible without changing the public API.

## URI Parsing and Validation

The parser accepts only `vless://` links in the MVP. It must:

1. Parse with a structured URI parser, not manual string splitting.
2. Decode the fragment into a display name, falling back to `server:port`.
3. Validate UUID and port.
4. Normalize query keys through a single mapping:
   - `encryption` -> `encryption`
   - `security` -> `security`
   - `flow` -> `flow`
   - `type` -> `network`
   - `sni` -> `sni`
   - `pbk` -> `public_key`
   - `sid` -> `short_id`
   - `fp` -> `client_fingerprint`
5. Require `security=reality` to have `pbk`/`public_key`.
6. Reject unsupported network types for this MVP instead of silently
   producing a wrong client configuration.
7. Preserve unknown query parameters in `extra_params`.

The original URI is never logged. Validation errors use stable machine-readable
codes such as `invalid_scheme`, `invalid_uuid`, `invalid_port`,
`missing_reality_public_key`, and `unsupported_network`.

## Mihomo Chain Compilation

For an orchestration with nodes `[entry, relay, exit]`, the compiler creates
private aliases for that orchestration:

```text
chain-a-01-entry
chain-a-02-relay
chain-a-03-exit
```

The generated proxy definitions are:

```yaml
proxies:
  - name: chain-a-01-entry
    type: vless
    # entry fields
  - name: chain-a-02-relay
    type: vless
    dialer-proxy: chain-a-01-entry
    # relay fields
  - name: chain-a-03-exit
    type: vless
    dialer-proxy: chain-a-02-relay
    # exit fields

proxy-groups:
  - name: chain-a
    type: select
    proxies:
      - chain-a-03-exit

rules:
  - MATCH,chain-a
```

This makes the client connection path entry -> relay -> exit -> target while
the selected proxy is the final exit alias. A single-node orchestration emits
no `dialer-proxy`. Each orchestration gets independent aliases so the same
stored node can be reused in multiple chains with different predecessors.

The output must not emit the deprecated `relay` proxy-group type. The frontend
will label the target as “Mihomo / Clash Meta” and warn that legacy Clash
clients may ignore or reject multi-hop fields.

The first MVP publishes one configured orchestration per subscription. The
data model supports multiple orchestrations, but the API can later add a
profile selector or an aggregate subscription without changing node storage.

## API Contract

### Nodes

- `GET /api/nodes`: list normalized nodes without `source_uri`.
- `POST /api/nodes/import`: parse and insert a VLESS URI; return `201` for a
  new node and `200` with `created=false` for a duplicate.
- `GET /api/nodes/{id}`: return full operator detail, including the original
  URI only on this authenticated operator surface.
- `PATCH /api/nodes/{id}`: update display name and enabled state.
- `DELETE /api/nodes/{id}`: delete a node unless an orchestration still uses
  it; return a conflict error rather than silently changing a chain.

### Orchestrations

- `GET /api/orchestrations`: list chains and node summaries.
- `POST /api/orchestrations`: create a named chain with ordered node IDs.
- `GET /api/orchestrations/{id}`: return the ordered editor payload.
- `PATCH /api/orchestrations/{id}`: replace name, description, and ordered
  node IDs transactionally.
- `DELETE /api/orchestrations/{id}`: delete the chain and revoke its token.
- `POST /api/orchestrations/{id}/token`: rotate the subscription token.
- `GET /api/orchestrations/{id}/preview`: return generated YAML for the UI.

### Public Subscription

- `GET /subscriptions/{token}.yaml`: look up the token hash, validate the
  referenced orchestration, compile the YAML, and return
  `text/yaml; charset=utf-8`.

The raw token is returned only when creating or rotating a token. The database
stores its hash, and logs never contain the raw URL or token.

## Frontend Design

The minimal Web UI has three operator views:

1. **Nodes**: import a share link, list nodes, edit display name, enable/
   disable, inspect normalized fields, and copy the source URI from detail.
2. **Orchestrations**: create a chain, drag nodes into client-entry-to-exit
   order, remove/reorder nodes, save, and validate.
3. **Subscription**: preview generated YAML, copy/download it, display the
   tokenized URL, and rotate the token.

Server state is fetched through one typed API client. The editor keeps only
its draft order locally and invalidates the orchestration query after save.
There is no global client-side store in the MVP.

## Docker Deployment

Production files:

- `docker-compose.yml`: backend, frontend, and persistent SQLite volume.
- `backend/Dockerfile`: Python runtime with an ASGI server.
- `frontend/Dockerfile`: Node build stage and Nginx runtime stage.
- `frontend/nginx.conf`: static assets plus reverse proxy routes.

The documented command is:

```bash
docker compose up --build -d
```

The SQLite database lives under a mounted `./data` directory. The backend
health check uses `/api/health`; the frontend depends on backend health before
being considered ready.

## Risks and Trade-offs

- `dialer-proxy` is Mihomo-specific; a generic Clash subscription cannot be
  promised. This is an intentional compatibility boundary.
- A node reused in multiple chains must be rendered as multiple aliases; the
  compiler must never mutate the stored node.
- Deleting a node used by a chain is blocked to prevent a published chain from
  silently becoming invalid.
- SQLite is appropriate for the single-operator MVP. PostgreSQL can be added
  later behind SQLAlchemy without changing the API contracts.
- Subscription tokens are bearer credentials. Hashing, rotation, and log
  redaction are required from the first implementation.
