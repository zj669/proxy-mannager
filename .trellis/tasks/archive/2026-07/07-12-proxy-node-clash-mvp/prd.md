# Proxy node storage and Clash subscription orchestration MVP

## Goal

Build a new self-hosted proxy node catalog and subscription orchestration service.
The MVP accepts VLESS share links, stores normalized proxy node data, lets an
operator arrange nodes into an ordered multi-hop chain, and generates a
Clash Meta/Mihomo YAML subscription from that arrangement.

The MVP is a control-plane and subscription generator. It does not deploy
sing-box/Xray servers, connect to remote machines over SSH, or execute the
233boy installer.

## Requirements

- Accept VLESS links in the form `vless://...` and parse their URI components:
  UUID, host, port, query parameters, and fragment name.
- Support the VLESS parameters needed by the supplied example, including
  `encryption`, `security`, `flow`, `type`, `sni`, `pbk`, and `fp`.
- Normalize parsed links into a stored proxy-node record while preserving the
  original link for traceability.
- Persist proxy nodes with a stable identifier, display name, protocol,
  address, port, transport/security options, timestamps, and enabled state.
- Prevent duplicate nodes from being created when the same source link is
  submitted more than once.
- Provide node listing, node detail, node creation/import, update, enable/
  disable, and deletion operations through the project API.
- Create an ordered orchestration from existing stored nodes. The order is
  defined as client entry -> relay nodes -> exit node.
- Generate a valid Clash Meta/Mihomo YAML subscription that uses
  `dialer-proxy` to make each later hop connect through the previous hop.
- Generate chain-specific proxy aliases at render time so one stored node can
  participate in multiple chains without its `dialer-proxy` settings leaking
  between subscriptions.
- Generate a named strategy group for each chain that selects the terminal
  exit proxy, and route traffic to the configured default chain.
- Mark the generated document as Mihomo/Clash Meta compatible; compatibility
  with legacy Clash clients is not promised when multi-hop fields are used.
- Map VLESS Reality/TCP fields to Clash-compatible fields, including UUID,
  server, port, `network: tcp`, `tls: true`, `servername`, `client-fingerprint`,
  `reality-opts.public-key`, and `flow` when present.
- Expose the subscription through a stable tokenized endpoint so a Clash/
  Mihomo client can fetch it without an interactive login.
- Return clear validation errors for malformed links, unsupported protocols,
  invalid ports, invalid UUIDs, missing required Reality fields, unknown node
  IDs, and empty orchestrations.
- Keep secrets out of normal logs and avoid returning the original link in
  list responses unless explicitly requested by an operator endpoint.

## Acceptance Criteria

- [ ] A valid VLESS Reality/TCP link like the one supplied by the user can be
  imported and round-tripped into a stored normalized node.
- [ ] Re-importing the same link does not create a second node.
- [ ] Invalid VLESS links are rejected with a field-level validation error.
- [ ] An operator can create an ordered multi-hop orchestration using stored
  node IDs in client-entry-to-exit order.
- [ ] The orchestration endpoint returns a Clash Meta/Mihomo YAML document with
  the expected VLESS Reality/TCP fields, generated aliases, and
  `dialer-proxy` links that represent the configured chain.
- [ ] The generated default strategy group points to the exit alias, so the
  client path is entry -> relay(s) -> exit -> target.
- [ ] A tokenized subscription endpoint returns the same generated YAML to a
  compatible Clash/Mihomo client.
- [ ] Unknown, disabled, deleted, or malformed orchestration members cannot be
  published.
- [ ] Automated tests cover URI parsing, normalization/deduplication,
  orchestration validation, and Clash YAML generation.
- [ ] The project has a documented local run and test command.

## Confirmed Facts

- This is a new project; the repository currently contains no application
  source code, tests, package manifest, or existing domain services.
- The user's primary input is a VLESS share link, for example:
  `vless://bc13673e-18a1-4197-8b5d-4c9fc958639c@82.41.50.93:14257?encryption=none&security=reality&flow=xtls-rprx-vision&type=tcp&sni=www.amazon.com&pbk=5sIUcwcRuKtpaX9zRwqPftkwRXjijkvBTE9E4QNy9SU&fp=chrome#233boy-reality-82.41.50.93`.
- The current implementation target is storage, ordered orchestration, and
  Clash subscription generation only.
- The first delivery surface is an API plus a minimal Web UI for operator
  workflows.
- The backend stack is FastAPI with SQLAlchemy and SQLite.
- The frontend stack is React with TypeScript and Vite.
- The project must provide Docker and Docker Compose files for one-command
  local or server deployment.
- Remote SSH deployment and proxy runtime management are explicitly deferred.

## Resolved Product Decisions

- The Web UI and API are both part of the first delivery.
- Orchestration is a real Clash Meta/Mihomo client-side multi-hop chain using
  `dialer-proxy`, not merely a list of independent nodes.
- Chain order is stored and displayed as client entry -> relay nodes -> exit.
- The generated subscription targets Clash Meta/Mihomo rather than promising
  compatibility with legacy Clash clients.

## Out of Scope

- SSH connection management and remote installation.
- Running or monitoring sing-box/Xray processes.
- Automatic chain construction, load balancing, health-based failover, or
  runtime health probing.
- User accounts, quotas, billing, traffic statistics, and multi-tenant access
  control.
- Importing every proxy protocol; non-VLESS protocols can be added later.
- Client-side subscription formats other than Clash Meta/Mihomo YAML.

## Notes

- Keep `prd.md` focused on requirements, constraints, and acceptance criteria.
- Lightweight tasks can remain PRD-only.
- For complex tasks, add `design.md` for technical design and `implement.md` for execution planning before `task.py start`.
