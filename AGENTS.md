# AGENTS.md

## Project

This is a Python multi-tenant audit logging platform using Hexagonal
Architecture. It ingests, queries, and verifies audit events.

## Task scope

- Read the relevant sections of `REQUIREMENTS.md` for expected behavior,
  `ARCHITECTURE.md` for design, and `PLANS.md` for milestone scope.
- Implement the requested task and preserve unrelated changes.
- If a task requires changing tenant isolation, audit event format, or
  integrity proof behavior, raise the design decision before editing.

## Code placement

- Put business rules in `src/audit_system/domain/`.
- Put use cases and ports in `src/audit_system/application/`.
- Put Flask routes, CLI commands, and queue consumers in `adapters/inbound/`.
  They validate and translate input, then call application use cases.
- Put MySQL, SQS, S3, and blockchain integrations in `adapters/outbound/`.
- Keep Flask, SQLAlchemy, boto3, and Web3 imports out of the domain and
  application layers. Access external systems through outbound ports.

## Audit platform rules

- Derive tenant context from authenticated, authorized identity. Scope
  tenant-owned reads and writes to that tenant, including in workers.
- Treat accepted audit event data as append-only during normal operation.
  Keep mutable processing status separate from the event data.
- Make ingestion and worker retries idempotent. Reprocessing the same
  event for the same tenant must not create duplicate audit records.
- Keep raw audit payloads and credentials out of application logs.
  Publish only the proof data specified in `ARCHITECTURE.md` on-chain.

## Local verification

- Use the local commands documented in `README.md` and `TESTING.md`.
- When changing tenant-scoped access, check that Tenant A cannot read or
  modify Tenant B's data. When changing retry behavior, check replay.
- Report what changed, which checks ran, their results, and any checks
  you could not run.
