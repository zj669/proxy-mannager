# Database Guidelines

> Database patterns and conventions for this project.

---

## Overview

<!--
Document your project's database conventions here.

Questions to answer:
- What ORM/query library do you use?
- How are migrations managed?
- What are the naming conventions for tables/columns?
- How do you handle transactions?
-->

The backend uses SQLAlchemy 2.x with SQLite for the single-operator MVP. The
database URL comes from `PROXY_MANAGER_DATABASE_URL`; Docker uses
`sqlite:////app/data/proxy_manager.db` and persists `/app/data`.

Application services own transaction boundaries. API routers should not build
ORM objects directly except by delegating to a service. Pure parsing and YAML
compilation must remain independent of the database.

---

## Query Patterns

<!-- How should queries be written? Batch operations? -->

Use `Session` dependencies from `app.core.db.get_db`. Query ORM entities with
SQLAlchemy `select`, resolve ordered association rows explicitly by
`OrchestrationNode.position`, and call `commit()` once the service operation is
valid. Refresh entities after commits when returning them to the API.

`ProxyNode.source_hash` is a unique SHA-256 canonical identity. Import must
check this value before insert and handle a concurrent `IntegrityError` by
rolling back and returning the existing node.

---

## Migrations

<!-- How to create and run migrations -->

The MVP bootstraps tables with `Base.metadata.create_all()` during FastAPI
lifespan. Any future production schema change must introduce Alembic before
changing persisted columns; do not silently rely on `create_all()` to migrate
existing installations.

---

## Naming Conventions

<!-- Table names, column names, index names -->

Tables and ORM classes use singular Python names and snake_case SQL names:
`proxy_nodes`, `orchestrations`, and `orchestration_nodes`. UUIDs are stored as
36-character strings for SQLite portability. Timestamps are UTC-aware
`datetime` values. Ordered memberships use a unique `(orchestration_id,
position)` constraint.

---

## Common Mistakes

<!-- Database-related mistakes your team has made -->

Do not store a raw subscription token when a hash is sufficient. Do not delete
a proxy node that still has orchestration memberships. Do not store an
orchestration's node order as an unvalidated JSON blob; the association table
provides foreign-key and ordering guarantees.
