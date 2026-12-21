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

### Requirement scenarios and verification ownership

The scenarios below make each requirement testable. The M01 contract checks
are assigned to the contract suite; runtime cases belong to the milestone
that implements the behavior. Section 9's V-cases are the stable case IDs;
test function names will be added there when those suites are implemented.
The [coverage map](specs/coverage-map.json) links the implemented specification
check callables and preserves runtime case groups as not implemented.

| Requirement | User scenario | Failure scenario | Acceptance check | Test owner / case |
|---|---|---|---|---|
| FR-01 | Producer submits a valid event with scope, stable ID, time, actor, action, resource and payload and receives a clear validation result. | Missing or malformed required data is rejected without acceptance; prohibited fields are not echoed in errors. | Valid fixture is accepted; each invalid fixture receives a field-safe validation error and creates no event. | M01, M04 owning suites; V11, V12 |
| FR-02 | Producer credential resolves its tenant and permitted application. | Missing, invalid, revoked or mismatched scope is denied. | Valid credential resolves only its grants; caller-supplied mismatched tenant is rejected. | M03, M04 owning suites; V07–V09, V15 |
| FR-03 | Producer receives a receipt after the event and processing intent are committed. | Database or intent-write failure prevents an accepted response. | Inject failure at each transaction write; otherwise receipt refers to durable event and intents. | M04, M05 owning suites; V13, V16–V18 |
| FR-04 | Producer retries an accepted key with identical content and gets the original receipt. | Same tenant/app/event ID with changed content returns conflict. | Replay yields one record and stable receipt; changed bytes conflict; distinct scope is independent. | M04 owning suites; V12–V17 |
| FR-05 | Authorized user accesses event, export, archive, proof or replay within granted scope. | Missing context or cross-tenant/object access is denied. | Tenant A cannot read, export, replay or mutate Tenant B data across each listed resource. | M03–M11 owning suites; V08, V09, V15, V21, V22, V27, V30, V40–V45 |
| FR-06 | Auditor searches permitted events with bounded filters and pagination. | Invalid bounds, unauthorized scope or unsupported filters are rejected. | Results and continuation are stable, bounded, and limited to authorized tenant/app scope. | M04, M10 owning suites; V15, V40 |
| FR-07 | Auditor exports authorized search results and the access is audited. | Unauthorized, oversized or malformed export is denied or bounded without leaking other records. | CSV rows match authorized query scope; export audit record is written; injection-safe cells are produced. | M10 owning suites; V41–V44 |
| FR-08 | Auditor views acceptance, archive and proof status for an event independently. | Missing or unauthorized event reference does not expose status. | Status response reports each stage separately, including pending and unknown states. | M04, M06–M10 owning suites; V25–V28, V32–V39, V44 |
| FR-09 | Archive processing continues for committed events while proof provider is unavailable. | Archive destination failure remains visible and recoverable without changing accepted event data. | With proof endpoint unavailable, archive completes independently; archive failure can resume without duplicate object. | M05–M09 owning suites; V24, V28–V30, V38 |
| FR-10 | Operator recovery resumes due work from durable checkpoints and reconciles uncertain outcomes. | Exhausted transient retries are visible; uncertain chain outcome is not blindly resubmitted. | Inject transient and ambiguous failures; completed stages are skipped and proof state is reconciled before retry. | M05, M09 owning suites; V18–V23, V29, V33–V39, V50 |
| FR-11 | Tenant administrator configures tenant-specific retention and access policy. | Invalid policy or unauthorized policy change is rejected; held data is not removed by retention. | Policy applies only to its tenant; legal hold and policy version are honored. Lifecycle semantics remain an open decision. | M03, M07, M10 owning suites; V09, V30, V31, V51 |
| FR-12 | Authorized administrator creates, suspends, resumes or revokes tenant/application access. | Unauthorized or invalid transition is denied and has no partial effect. | Each allowed transition changes effective access and emits an audit record; revoked access fails closed. | M03, M04, M10 owning suites; V07–V10, V44, V45 |
| FR-13 | Operator inspects retry, failed-stage and dead-letter work and requests scoped replay with a reason. | Unauthorized, unscoped or reasonless replay is rejected. | Inspection is scoped; replay records actor/reason and does not duplicate completed side effects. | M05, M09, M10 owning suites; V19–V23, V35–V39, V44 |
| FR-14 | Operator configures storage, queue and proof destinations for an installation. | Missing, invalid or unavailable required configuration prevents readiness or fails closed at use. | Valid configuration selects intended adapters; invalid config is reported without exposing secrets. Format and secret-provider choices remain open. | M02, M07, M08, M11–M15 owning suites; V01–V06, V30, V46–V65 as selected |

### Requirement priorities

FR-01–FR-10 are **P0**. FR-11–FR-14 are **P1**. The priority labels and
requirement intent are unchanged from the review draft.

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
