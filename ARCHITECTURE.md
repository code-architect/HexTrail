<!--# Architecture

## 1. Document Status

Status: Proposed architecture

This document describes a proposed implementation
for the Audit Logging & Integrity Framework.

The product requirements are documented in
REQUIREMENTS.md and the PRD.

Technology and deployment decisions that have not
been approved remain open.

## 2. Architecture Goals

The architecture should:

- Keep business rules independent of external technologies.
- Support tenant-scoped access.
- Accept audit events durably.
- Keep event acceptance, archive, and proof status separate.
- Allow external integrations to be changed through adapters.
- Support recovery after temporary failures.
- Support local development and testing.
- Run in the adopting organization's environment.

## 3. Proposed Architecture Style

The proposed architecture is a Python-based
hexagonal modular monolith.

The system is divided into:

1. Driving side.
2. Inbound adapters.
3. Inbound ports.
4. Application core.
5. Outbound ports.
6. Outbound adapters.
7. External systems.

A modular monolith means that the business capabilities
are organized as modules within one application codebase.

Some parts, such as background processing, may run
as separate processes from the same codebase.

## 4. High-Level Structure

    External clients
           |
           v
    Inbound adapters
           |
           v
    Inbound ports
           |
           v
    Application core
           |
           v
    Outbound ports
           |
           v
    Outbound adapters
           |
           v
    External systems

The application core defines the business behavior
and the contracts it needs.

Adapters translate between those contracts and
external technologies.

## 5. Driving Side

The following clients may interact with the system:

- Applications sending audit events.
- Command-line users and operators.
- Authorized auditors using a web interface.
- Tenant administrators.
- Other authorized event producers.

## 6. Inbound Adapters

Inbound adapters receive requests and translate them
into application commands or queries.

### 6.1 REST API Adapter

Proposed technology:

- Python.
- Flask.
- JSON over HTTP.

Responsibilities:

- Receive requests.
- Perform transport-level input handling.
- Establish authenticated context.
- Call the appropriate inbound port.
- Translate results and errors into HTTP responses.

### 6.2 CLI Adapter

Proposed technology:

- Flask CLI or Click.

Responsibilities:

- Accept command-line arguments.
- Call application use cases.
- Display results to operators.

### 6.3 Web UI Adapter

Proposed technology:

- Flask.
- Jinja2.
- HTML, CSS, and JavaScript.

Responsibilities:

- Present search and status pages.
- Translate user actions into application calls.
- Display results within the user's authorized scope.

### 6.4 Administrative Adapter

Responsibilities:

- Receive tenant and application administration requests.
- Pass authenticated context to administration use cases.
- Return administration results.

The final interfaces and authentication mechanism are TBD.

## 7. Inbound Ports

Inbound ports define the operations offered by
the application core.

Proposed ports include:

- Audit event ingestion.
- Audit search and export.
- Integrity status and verification.
- Tenant and application administration.

Ports may be represented with Python protocols
or abstract interfaces.

An inbound adapter calls a port. The application
provides the corresponding use case.

## 8. Application Core

The application core contains application use cases,
domain models, and domain rules.

It must not depend directly on Flask, SQLAlchemy,
boto3, or a blockchain provider.

### 8.1 Application Use Cases

Proposed use cases:

- Accept an audit event.
- Search audit events.
- Export authorized results.
- Retrieve archive and proof status.
- Verify integrity evidence.
- Manage tenant and application access.
- Request authorized replay.

Use cases coordinate business operations and call
outbound ports when external capabilities are needed.

### 8.2 Domain Models

Proposed domain concepts:

- AuditEvent.
- Tenant.
- Application.
- Actor.
- Resource.
- AccessPolicy.
- RetentionPolicy.
- ArchiveStatus.
- IntegrityProof.
- ProcessingStatus.

The final fields and relationships are TBD.

### 8.3 Domain Rules

The core is responsible for rules such as:

- Tenant scope must be applied to tenant-owned data.
- A duplicate event key with identical content returns
  the prior acceptance result.
- A duplicate event key with different content
  produces a conflict.
- Accepted, archived, and proof statuses are distinct.
- Privileged actions and authorized replay are auditable.

## 9. Outbound Ports

Outbound ports define capabilities required by
the application core.

Proposed ports include:

- Audit repository.
- Unit of work / transaction.
- Queue.
- Archive storage.
- Integrity anchor / blockchain.
- Configuration.
- Secrets.
- Domain event publisher.
- Notifications.
- Metrics.

The final set of interfaces will be refined as
each feature is implemented.

## 10. Outbound Adapters

Outbound adapters implement the interfaces required
by the application core.

### 10.1 Persistence Adapter

Proposed local technology:

- MySQL.
- SQLAlchemy.
- A MySQL driver.
- Alembic for schema migrations.

Responsibilities:

- Store and retrieve audit data.
- Apply tenant scope to repository operations.
- Manage transactions.
- Persist processing state and outbox records.

### 10.2 Queue Adapter

Proposed local technology:

- boto3.
- LocalStack SQS emulation.

Responsibilities:

- Publish and receive messages.
- Map queue messages to application data.
- Acknowledge successfully handled messages.

### 10.3 Archive Adapter

Proposed local technology:

- boto3.
- LocalStack S3 emulation.

Responsibilities:

- Write and retrieve archived payloads.
- Return archive references.
- Report archive outcomes.

### 10.4 Blockchain Adapter

Proposed local technology:

- web3.py.
- Foundry Anvil.
- A Solidity contract, if approved.

Responsibilities:

- Submit approved proof data to the local chain.
- Query transaction and provider outcomes.
- Map provider results to application statuses.

The proof format, contract, confirmation policy,
and chain selection are TBD.

### 10.5 Configuration and Secrets Adapters

Proposed local technologies:

- Environment variables for bootstrap configuration.
- LocalStack Parameter Store and Secrets Manager
  emulation when those integrations are exercised.

Real credentials must not be stored in source control.

### 10.6 Event, Notification, and Metrics Adapters

Possible local technologies:

- LocalStack EventBridge and SNS emulation.
- Prometheus-compatible Python instrumentation.

These integrations will be added only when their
corresponding capabilities are implemented.

## 11. Proposed Local Technology Stack

| Component | Proposed Technology |
|---|---|
| Language | Python 3.12 |
| REST API | Flask |
| CLI | Flask CLI or Click |
| Web UI | Flask and Jinja2 |
| Database | MySQL |
| Database access | SQLAlchemy and a MySQL driver |
| Migrations | Alembic |
| AWS SDK | boto3 |
| Local AWS emulation | LocalStack |
| Local EVM node | Foundry Anvil |
| Blockchain client | web3.py |
| Containers | Docker and Docker Compose |
| Metrics | Prometheus-compatible instrumentation |
| Testing | pytest |

These technologies are proposed for local development.
Exact versions and deployment support are TBD.

## 12. Main Event Ingestion Flow

1. A producer submits an audit event.
2. The inbound adapter receives the request.
3. Authentication establishes the caller's identity.
4. The system resolves the authorized tenant and
   application context.
5. The inbound adapter invokes the ingestion use case.
6. The application validates the event and checks
   for an existing event with the same identity.
7. For a new valid event, the system commits the event
   and processing intent durably.
8. The system returns an acceptance receipt.
9. Later processing updates archive and proof status
   independently.

The exact API contract and event schema are TBD.

## 13. Proposed Durable Processing Design

A transactional outbox is proposed for coordinating
database changes with later message publication.

Within one database transaction:

1. Store the accepted audit event.
2. Store a record representing the processing intent.
3. Commit both records together.

After commit:

4. A publisher reads committed outbox records.
5. It sends work to the configured queue.
6. The system records publication progress.
7. Consumers process work with duplicate delivery in mind.

Retries and duplicate messages are expected. Side-effect
idempotency and reconciliation must be designed for
each external provider.

An uncertain blockchain submission must be reconciled
before deciding whether to submit again.

## 14. Tenant Isolation

The design must:

- Establish trusted tenant context from authenticated identity.
- Pass tenant context through application operations.
- Scope repository reads and writes to the authorized tenant.
- Apply authorization to search, export, archive, proof,
  replay, and administration.
- Reject missing or invalid tenant context.

The exact database isolation model and authentication
mechanism are TBD.

## 15. State Model

The system maintains distinct status concepts:

- Event acceptance status.
- Archive status.
- Integrity proof status.
- Processing and retry status.

An accepted event does not imply that archiving
or integrity anchoring has completed.

The detailed state transitions are TBD.

## 16. Local Runtime

The proposed local setup uses Docker Compose to
start the required services for a development milestone.

Possible services include:

- Flask application.
- MySQL.
- LocalStack.
- Anvil.
- Prometheus.

The services required for a particular milestone
will depend on the capability being developed.

Containers communicate over the Compose network.
Client tools on the host use published ports.

Local emulator support, credentials, persistence,
and startup configuration must be verified.

## 17. Security and Data Handling

- Access is denied by default.
- Secrets are provided through configuration
  or a secrets provider.
- Audit payloads and credentials are not written
  to application logs.
- Privileged actions are auditable.
- Backup and restore behavior must be documented
  for supported deployments.
- The product threat model and sensitive-data
  handling details are TBD.

## 18. Proposed Project Structure

    audit-logging-system/
    ├── AGENTS.md
    ├── REQUIREMENTS.md
    ├── ARCHITECTURE.md
    ├── PLANS.md
    ├── PROGRESS.md
    ├── DECISIONS.md
    ├── TESTING.md
    ├── README.md
    ├── src/
    │   └── audit_system/
    │       ├── domain/
    │       ├── application/
    │       │   ├── use_cases/
    │       │   └── ports/
    │       ├── adapters/
    │       │   ├── inbound/
    │       │   └── outbound/
    │       └── bootstrap/
    ├── migrations/
    ├── tests/
    ├── pyproject.toml
    ├── compose.yaml
    └── .gitignore

This structure is proposed and can be refined
as implementation begins.

## 19. Open Architecture Decisions

1. Authentication and authorization mechanism.
2. Tenant isolation model at the database layer.
3. Final audit event schema and canonical representation.
4. Database and adapter selection for supported deployments.
5. Outbox publisher and consumer execution model.
6. Archive storage and retention enforcement.
7. Hash input, batching, and proof format.
8. Blockchain network and confirmation policy.
9. Local emulator versions and supported capabilities.
10. Backup, restore, and recovery procedures.
11. Throughput, latency, availability, RPO, and RTO targets.
12. Deployment profiles and supported environments.

Record approved decisions and their trade-offs
in DECISIONS.md.-->
