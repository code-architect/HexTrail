# Requirements

## 1. Project Overview

The Audit Logging & Integrity Framework is a free,
customer-deployed system for collecting, storing,
searching, and verifying audit events.

Each adopting organization runs its own installation
and manages its own tenants, access policies,
and retention policies.

This document is based on PRD review draft v0.1.
Requirements and open decisions remain subject to review.

## 2. Product Goals

The system should:

- Accept audit events from authorized applications.
- Store accepted audit events durably.
- Keep tenant data isolated.
- Allow authorized users to search and export events.
- Track archive and integrity proof status separately.
- Recover processing after temporary failures.
- Run in the adopting organization's own environment.

## 3. Actors

### Adopting Organization / Operator

- Deploys and operates its installation.
- Configures tenants, credentials, storage, and policies.
- Inspects failed work and performs authorized replay.

### Tenant Administrator

- Manages authorized users and access for their tenant.
- Manages tenant-specific policies.
- Cannot access another tenant's data.

### Authorized Auditor / Tenant User

- Searches events within the authorized scope.
- Views archive and integrity proof status.
- Exports authorized results as CSV.

### Event Producer

- Submits audit events through an authorized interface.

### Platform Administrator

- Manages installation-level configuration.
- Performs administrative actions that are auditable.

## 4. Scope

### 4.1 Included in Version 1

- Audit event ingestion and validation.
- Authentication and tenant/application authorization.
- Durable event acceptance.
- Duplicate event handling.
- Tenant-scoped audit search.
- CSV export.
- Asynchronous archive and integrity proof processing.
- Separate acceptance, archive, and proof statuses.
- Retry, reconciliation, failure visibility,
  and authorized replay.
- Customer-managed deployment.

### 4.2 Outside Version 1

- A centrally hosted multi-customer SaaS service.
- A fixed tenant hierarchy imposed on every adopter.
- A fixed retention duration for every adopter.
- A third-party custom adapter plugin contract.
- A guarantee of production blockchain finality.
- A commitment to a specific compliance certification.
- A mandatory cloud, database, queue, archive,
  or blockchain provider.

## 5. Functional Requirements

### FR-01 — Audit Event Envelope [P0]

The system must accept an audit event containing:

- Tenant and application scope.
- A stable event ID.
- Event time.
- Actor, action, and resource context.
- Customer payload.

The system must return a clear validation error
when an event fails validation.

The final required-field schema is TBD.

### FR-02 — Authentication and Scope [P0]

The system must resolve the authorized tenant and
application scope from the caller's credentials.

The system must reject a request when a caller-provided
tenant value does not match the authorized scope.

### FR-03 — Durable Acceptance [P0]

The system must durably commit the event and its
subsequent processing intent before returning an
accepted response.

The response must include an acceptance status
and receipt.

### FR-04 — Idempotency [P0]

The system must identify an event using:

- Tenant.
- Application.
- Event ID.

When the same key and content are submitted again,
the system must return the previous acceptance result
without creating a duplicate record.

When the same key is submitted with different content,
the system must return a conflict.

### FR-05 — Tenant Isolation [P0]

The system must enforce tenant authorization for:

- Event search and retrieval.
- CSV export.
- Archive lookup.
- Proof lookup.
- Retry and replay.
- Administrative actions.

Missing or invalid tenant context must result
in denied access.

### FR-06 — Audit Search [P0]

An authorized user must be able to search events
within their authorized tenant and application scope.

The search must support pagination and bounded queries.

The exact filter list is TBD.

### FR-07 — CSV Export [P0]

An authorized user must be able to export results
within their authorized scope as CSV.

The system must audit export access.

Export size limits and synchronous or asynchronous
behavior are TBD.

### FR-08 — Integrity Status [P0]

The system must expose an event's integrity
and proof status.

Acceptance, archive, and proof status must be
represented separately.

### FR-09 — Archive Independence [P0]

The system must allow archiving of committed events
to continue when the integrity provider is unavailable.

The archive outcome must be independently queryable.

### FR-10 — Retry and Reconciliation [P0]

The system must support:

- Bounded retries with backoff for transient failures.
- Durable checkpoints.
- Skipping completed stages when processing resumes.
- Reconciliation of uncertain provider outcomes.

An uncertain blockchain outcome must not be
blindly resubmitted.

### FR-11 — Tenant Policies [P1]

The system must support tenant-specific retention
and access policies.

No fixed global retention duration is imposed.

Policy enforcement lifecycle and legal-hold
semantics are TBD.

### FR-12 — Administration [P1]

An authorized administrator must be able to create,
suspend, resume, or revoke tenant/application access.

Each privileged change must produce an audit record.

### FR-13 — Failed Work Visibility [P1]

An operator must be able to inspect retries,
failed stages, and dead-letter work.

Authorized replay must be scoped and record the reason.

### FR-14 — Configuration [P1]

An installation must support configuration of:

- Storage destinations.
- Queue destinations.
- Integrity proof destinations.

The configuration format, secrets provider,
and adapter choices are TBD.

## 6. Non-Functional Requirements

### NFR-01 — Security

- Access must be denied by default.
- Cross-tenant read and write attempts must be rejected.
- Credentials and secrets must not be stored
  in source code or version control.
- Privileged actions and replay must be auditable.

### NFR-02 — Data Privacy

- Audit payloads, credentials, and secrets
  must not be exposed in application logs.
- Sensitive-data masking and redaction policy is TBD.

### NFR-03 — Reliability and Recovery

- Committed events must survive temporary downstream
  dependency failures.
- The system must provide a way to resume processing.
- Backup, restore, and recovery procedures must be
  documented for each supported deployment.

### NFR-04 — Observability

The system must expose information about:

- Provider outages.
- Exhausted retries.
- Queue backlog.
- Pending integrity proofs.
- Failed processing stages.

### NFR-05 — Performance and Availability

Throughput, latency, availability, RPO, and RTO
targets are TBD.

Targets will be determined after measurement
and stakeholder agreement.

### NFR-06 — Deployment

The framework must support deployment in the
adopting organization's own environment.

A reproducible setup for local development and testing
is a goal.

Supported operating systems and runtimes are TBD.

## 7. Main Acceptance Criteria

### AC-01 — Valid Event

Given an authorized producer and a valid event,
when the event is submitted,
then the system returns an accepted receipt only
after the event and processing intent are durably committed.

### AC-02 — Duplicate Event

Given an accepted event,
when the same tenant and application submit the
same event ID and content again,
then the system returns the previous acceptance result
without creating a duplicate record.

### AC-03 — Conflicting Event

Given an accepted event,
when the same tenant and application submit the
same event ID with different content,
then the system returns a conflict.

### AC-04 — Tenant Isolation

Given credentials authorized for Tenant A,
when the caller attempts to access Tenant B's event,
archive, proof, or export,
then access is denied.

### AC-05 — Separate Statuses

Given an event has been accepted and archived,
when its integrity proof is still pending,
then the archive and proof statuses are shown separately.

### AC-06 — Dependency Failure

Given an event has been durably committed,
when an archive, queue, or proof dependency is
temporarily unavailable,
then the committed event remains available for recovery
and processing can resume.

### AC-07 — Authorized Export

Given an authenticated user,
when the user exports search results,
then the CSV contains only records within their
authorized tenant and application scope.

### AC-08 — Retry and Replay

Given a worker crash, duplicate delivery, or retry,
when the same logical event or batch is processed again,
then a second archive or proof side effect must not
be created.

### AC-09 — Uncertain Proof Outcome

Given an uncertain proof provider outcome,
when the system displays the outcome,
then it is shown as pending or unknown and is reconciled
before any resubmission decision.

## 8. Open Decisions

The following items require further discussion:

1. Open-source publication and license.
2. Tenant onboarding and role matrix.
3. Audit envelope schema and payload limits.
4. Timestamp and schema-versioning rules.
5. Retention, deletion, and legal-hold behavior.
6. Search filters and CSV export limits.
7. Hash input, batching, and proof format.
8. Blockchain provider and confirmation policy.
9. Supported databases, queues, and archive systems.
10. Authentication mechanism and credential lifecycle.
11. Throughput, latency, availability, RPO, and RTO.
12. Supported deployment environments.
