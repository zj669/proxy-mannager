# Logging Guidelines

> How logging is done in this project.

---

## Overview

<!--
Document your project's logging conventions here.

Questions to answer:
- What logging library do you use?
- What are the log levels and when to use each?
- What should be logged?
- What should NOT be logged (PII, secrets)?
-->

The backend currently uses Python's standard `logging` configured from
`PROXY_MANAGER_LOG_LEVEL`. Keep application logs useful for operators without
printing proxy credentials or bearer URLs.

---

## Log Levels

<!-- When to use each level: debug, info, warn, error -->

Use `INFO` for lifecycle and successful operational events, `WARNING` for
recoverable invalid external input, and `ERROR` for unexpected failures. Domain
validation errors are returned to clients and do not need a traceback log.

---

## Structured Logging

<!-- Log format, required fields -->

When adding structured logs, include operation and entity IDs, never raw URI
values. Prefer key/value fields or stable message prefixes so Docker logs can
be searched.

---

## What to Log

<!-- Important events to log -->

It is safe to log service startup, database initialization, and aggregate node
orchestration counts. Do not log VLESS links, UUIDs, Reality keys, subscription
tokens, or query strings.

---

## What NOT to Log

<!-- Sensitive data, PII, secrets -->

The original VLESS link and subscription token are bearer/secrets. Redact them
before logging. Do not add request-body logging middleware to the API.
