# Progress

## Completed — Milestone 1 (in progress): Audit Event Ingestion

- PLANS.md: milestone 1 plan (scope, out-of-scope, definition of done).
- Domain layer:
  - `src/audit_system/domain/value_objects.py` — EventId, TenantId,
    ApplicationId, Actor, Resource.
  - `src/audit_system/domain/status.py` — acceptance/archive/proof/processing
    status constants (kept separate per ARCHITECTURE.md §15).
  - `src/audit_system/domain/exceptions.py` — AuditDomainError,
    InvalidAuditEventError, ConflictingAuditEventError.
  - `src/audit_system/domain/audit_event.py` — AuditEvent aggregate with
    content_signature-based duplicate detection, is_accepted(),
    content_matches(). No external framework imports.
- Application layer:
  - `src/audit_system/application/ports/repository.py` — AuditRepository port.
  - `src/audit_system/application/ports/unit_of_work.py` — UnitOfWork port.
  - `src/audit_system/application/use_cases/ingest_audit_event.py` —
    IngestAuditEventUseCase handling new events, duplicates, and conflicts,
    returning an AcceptanceReceipt.
- Tests (7 passing):
  - `tests/test_audit_event.py` — duplicate detection, acceptance default.
  - `tests/test_ingest_use_case.py` — new event commit, duplicate dedup,
    conflict on differing content.

## Not yet done

- Flask REST inbound adapter (`POST /audit-events`).
- SQLAlchemy/MySQL outbound repository + unit of work.
- Bootstrap / app wiring.
- Requirements file for third-party deps (Flask, SQLAlchemy, etc.).

## Blockers / open decisions

- Authentication mechanism for FR-02 is TBD (milestone 1 uses a placeholder
  authenticated context).
