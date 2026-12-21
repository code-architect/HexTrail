# Plans

## Milestone 1 — Audit Event Ingestion

Goal: Accept a valid audit event from an authorized producer, durably commit it
with its processing intent, return an acceptance receipt, handle duplicates and
conflicts, and enforce tenant scope.

Requirements covered: FR-01, FR-02, FR-03, FR-04, FR-05.
Acceptance criteria: AC-01, AC-02, AC-03, AC-04.

### Scope (in)

- Domain models: `AuditEvent` and value objects (Tenant, Application, Actor,
  Resource, EventId).
- Domain rules: tenant-scoped access, duplicate-key dedup with identical
  content returns prior acceptance result, duplicate key with different content
  returns a conflict, acceptance/archive/proof statuses distinct.
- Application use case: ingest an audit event.
- Ports: audit repository, unit of work / transaction.
- Inbound adapter: Flask REST endpoint `POST /audit-events`.
- Outbound adapter: SQLAlchemy/MySQL audit repository.
- Unit tests for domain rules and the ingest use case.

### Scope (out, later milestones)

- Archive and integrity proof processing (FR-08, FR-09, FR-10).
- Search and CSV export (FR-06, FR-07).
- Retry/reconciliation workers and queue (FR-10).
- Tenant/application administration (FR-12).
- Authentication mechanism (FR-02 — TBD; Milestone 1 uses a placeholder
  authenticated context).

### Definition of done

- `POST /audit-events` accepts a valid event and returns an acceptance receipt
  after durable commit.
- Re-submitting the same tenant/application/event ID/content returns the prior
  receipt without a duplicate record.
- Same key with different content returns a conflict.
- Tenant-scoped reads/writes are enforced.
- Tests pass; no Flask/SQLAlchemy imports in domain or application layers.

## Future milestones (not yet scheduled)

- Archive and integrity proof processing with separate statuses.
- Audit search, pagination, and CSV export.
- Queue-based async processing with retry, reconciliation, and replay.
- Tenant/application administration.
- LocalStack SQS/S3, MySQL, Anvil integration.
