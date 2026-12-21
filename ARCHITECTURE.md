# Audit Logging & Integrity Framework | System architecture

**ARCHITECTURE.md · Proposed v1 reference implementation · 21 December 2026**

A customer operates one installation with multiple tenants and source applications. The system accepts an event durably, returns an immutable receipt, and builds evidence asynchronously. Every view distinguishes what was stored from what can be independently verified.

[System](#system) · [Components](#components) · [Decisions](#fixes) · [Contracts](#contracts) · [Execution](#execution) · [Local environment](#commands) · [Tests](#tests) · [Requirements](#coverage) · [Release](#finish)

**For Claude Code and Codex.** Use this document for behavior and boundaries. If the plan is unavailable, follow the matching step IDs in section 5. Use `PLANS.md` for the ordered task ledger and `PROGRESS.md` for verified work. Inspect the actual checkout, applicable instructions, `.specify/memory/constitution.md` if present, accepted decisions and requirements. Preserve intentional deletions. Resolve conflicting accepted requirements explicitly. Do not claim a component exists because it appears here.

```text
Read ARCHITECTURE.md sections 1–4 and the current milestone in section 5.
Confirm the last verified checkpoint in PROGRESS.md and inspect the working tree.
Implement the first unfinished authorized task in PLANS.md. Start with its
acceptance case in section 7. Keep adapters outside the core. Run affected
regression and failure tests, record actual commands, outcomes and remaining
risks, and resume at the next task in that milestone. Stop at its exit gate
unless a longer run was requested. Use synthetic local services by default.
```

<a id="system"></a>

## 1. System context and ownership

The baseline follows the English PRD v0.1 and the six supplied views. An adopter may offer this service internally to many products. Hosted multi-customer operation would require a separate decision on installation ownership, support access, residency and billing. The local reference uses all three destinations. The application database remains mandatory for durable receipt and work coordination.

```mermaid
flowchart TD
  P["Producer application"] --> A["Flask ingestion"]
  U["Auditor or admin"] --> B["Jinja, REST or CLI"]
  A --> C["Scoped use cases"]
  B --> C
  C --> D[("MySQL records and outbox")]
  D --> R["Relay"]
  R --> Q["Stage queues"]
  Q --> W["Worker entry points"]
  W --> C
  T["Reconciler"] --> C
  C --> O["Versioned object archive"]
  C --> E["Registry and signer"]
```

The arrows show runtime calls across use cases. Only authorized background use cases can initiate archive writes or anchoring. The HTTP acceptance path terminates at the database commit.

| Question | Authority | How to recover or validate |
|---|---|---|
| Who may act now? | Valid credential plus current membership, grant and policy | Reject an invalid session and recheck the grant on the writer |
| Was an event accepted? | Committed scoped event and receipt | Look up the original producer tuple on the writer |
| What remains to run? | Durable job and attempt ledger | Rebuild dispatch from eligible nonterminal rows |
| Which bytes were accepted? | Canonical bytes and digest | Compare exact object version or user-supplied evidence with commitment |
| Which events formed this proof? | Frozen ordered membership and manifest | Recompute each link and path using recorded versions |
| Was a root anchored? | Correct registry on the canonical network | Verify mapping, successful transaction and block against policy |
| Which site can mutate data? | Exclusive deployment authority and enforced fencing | Prove prior site isolation before transferring control |

### Security boundaries

The [M01.06 threat model](docs/security/threat-model.md) records the actors,
read/modify/delete capabilities, prevention/detection controls, limits before
and after independent anchoring, and planned V-case evidence for each boundary.
It is a design review; runtime controls require their milestone evidence.

1. Treat producer assertions, user filters, queue fields and RPC responses as untrusted. Bind every resource to a verified scope. Role checks and scoped storage constraints must agree.
2. Separate operator, migrator, serving, archive, signer and recovery privileges. The regular API cannot sign transactions, administer buckets or alter sealed history.
3. Protect transport outside loopback, encrypt persistent stores and backups, and obtain secrets via references. A compromised DB administrator can alter unanchored evidence. Compare independent archived manifests and external commitments to detect later changes.
4. Log administrative changes and recovery access in a restricted trail. An operator with equivalent control over all copies and signing infrastructure is outside the independent assurance boundary.
5. Never claim that a root establishes real-world truth, complete capture of producer activity or legal certification.

### Destination policy

Use the full pipeline for v1 acceptance. If an adopter selects per-tenant destinations, model the choice as a versioned policy, restricted to approved administrators. Resolve it before acceptance, snapshot its ID on the event and persist the required intent set atomically. The reference requires both archive and integrity. A reduced profile needs explicit product approval, a revised capability matrix and tests. Expose disabled work as `NOT_CONFIGURED`, never as success. A chain-only proof cannot reconstruct a payload. Do not discard the transactional store to implement a destination preference.

<a id="components"></a>

## 2. Hexagonal components

```mermaid
flowchart TD
  A["HTTP, CLI, browser, timer, delivery"] --> I["Inbound ports"]
  I --> U["Application orchestration"]
  U --> D["Domain values and rules"]
  U --> O["Outbound protocols"]
  S["SQLAlchemy and boto3 adapters"] -.-> O
  W["Web3 and signer adapters"] -.-> O
  H["Composition root"] --> S
  H --> W
  H --> U
```

Solid arrows show source dependencies. Dashed arrows mean implementation of a core-owned protocol. Bootstrap creates settings and connection pools once per process after process creation. Give each request or delivery a fresh unit of work, immutable context and correlation ID. Never pass Flask globals, live ORM objects or SDK exceptions across a port.

### Component responsibilities

| Module | Inbound operation | Owns | Collaborators |
|---|---|---|---|
| Identity | ResolveContext, ChangeGrant, RotateKey | Principals, memberships, policies and revocations | Credential verifier, clock, control audit |
| Ingestion | AcceptEvent | Event, content, receipt and acceptance cursor | Authorization, canonicalizer, transactional job writer |
| Discovery | FindEvents, ReadStatus, ExportCsv | Query projections and export records | Scoped reader, field policy, CSV encoder |
| Delivery | DispatchDue, ClaimJob, FinishJob | Leases, dispatches, attempts and replay | Queue and unit of work |
| Integrity | AppendLink, CloseRange, SealBatch | Ordered links, sealed membership and manifest | Head lock, pure proof functions, job writer |
| Archive | StoreEvidence, FetchEvidence | Object receipts and verification observations | Versioned object port, key service |
| Anchoring | PrepareAnchor, SendSaved, Observe | Deployment identity, nonce reservations and attempts | Signer, RPC, registry and authority |
| Verification | VerifyEvent, VerifyRange | Time-stamped reports | Evidence reader, chain observer, independent verifier |
| Operations | Reconcile, Replay, PlaceHold | Recovery runs, control actions and failure disposition | Stage owners, alerts and authority |

A module may coordinate another through an application service inside the same transaction. Only the owning repository mutates its records. The application opens and commits the unit of work. Repository methods may flush to expose constraints but cannot commit independently.

### Port contracts

| Core protocol | Required semantics | Local / deployed adapter |
|---|---|---|
| UnitOfWork | Commit atomically, roll back on failure, classify ambiguous outcome | SQLAlchemy with MySQL / RDS |
| EventStore | Find by scoped producer key, append once, read by scoped reference | InnoDB with composite constraints |
| WorkStore | Claim due rows, renew token, transition only current generation | MySQL with DB time |
| JobQueue | Publish one reference, receive, extend, delete by receipt handle | boto3 to Floci / SQS |
| ArchiveStore | Create if absent, inspect exact version, read verified stream | Floci S3 / S3 |
| ChainReader | Identify network, read transaction, receipt, block and registry | Web3.py to Anvil / approved RPC endpoints |
| TransactionSigner | Accept only validated immutable intents, return protected signed result | Test signer / qualified managed signer |
| Config and Secrets | Resolve validated version or fail closed | Local bootstrap and Floci / SSM and Secrets Manager |
| Clock and IDs | UTC timestamps, deterministic test values, opaque random production IDs | Injected adapters |
| Signals | Publish safe event, record outcome, deliver alert, emit metrics | EventBridge, SNS, OTel / CloudWatch |
| WriterAuthority | Prove holder, role, epoch and expiry before mutation | Single local writer / independent regional gate |

### Data relationships

```mermaid
erDiagram
  TENANT ||--o{ APP_GRANT : authorizes
  APP_GRANT ||--o{ EVENT : scopes
  EVENT ||--|| RECEIPT : receives
  EVENT ||--o| CHAIN_ENTRY : advances
  BATCH ||--|{ MEMBER : contains
  CHAIN_ENTRY ||--o| MEMBER : joins
  BATCH ||--o| MANIFEST : seals
  MANIFEST ||--o{ ANCHOR_ATTEMPT : tracks
  JOB ||--|{ DISPATCH : schedules
  JOB ||--o{ ATTEMPT : records
```

Each job has one typed subject. Use constrained association rows for event, batch or operational work, with scope-preserving foreign keys. Require exactly one matching association for the stage. Prevent a polymorphic identifier from bypassing parent validation. Use different receipt tables for acceptance and storage.

### Acceptance sequence

```mermaid
sequenceDiagram
  participant P as Producer
  participant A as API
  participant U as Use case
  participant D as MySQL
  P->>A: Submit stable ID and content
  A->>U: Validated command and identity
  U->>D: Begin, recheck grant and key
  alt Existing key
    D-->>U: Original digest and receipt
    U-->>A: Same content or conflict
    A-->>P: Original 202 or 409
  else New event
    U->>D: Insert event, receipt, jobs and outbox
    U->>D: Commit
    D-->>U: Durable commit
    U-->>A: Stored receipt
    A-->>P: 202 with status URL
  end
```

The existing-key branch closes its read transaction before replying. A lost commit response follows the recovery path in 4.2. A collision during insert rolls back the entire losing unit, including the sequence increment.

### Durable fan-out

```mermaid
flowchart TD
  E["Committed receipt"] --> A["Archive event bytes"]
  E --> C["Append ordered link"]
  C --> F["Freeze range by size or time"]
  F --> S["Seal immutable manifest"]
  S --> M["Archive manifest"]
  S --> B["Anchor saved root"]
  B --> R["Reconcile receipt and block"]
  R --> V["Check individual inclusion"]
  A --> D["Independent status projection"]
  M --> D
  V --> D
```

The status projection can answer before any branch finishes. Build it first as a scoped SQL read. Introduce materialization only after measurement. A materialized copy must carry source version, refresh time and a rebuild command. Never use it to authorize a request or decide whether a producer retry is new.

<a id="fixes"></a>

## 3. Reconciled architecture and missing links

The review draft PRD v0.1 defines FR-01 through FR-14. The six diagrams supply the local development blueprint, AWS recovery model, technology map, logical ports, Compose layout and original platform overview. Use the following resolutions in the implementation. They are project design defaults where the PRD left choices open. Record changes explicitly.

| Gap or disagreement | Resolution to build | Proof of closure |
|---|---|---|
| LocalStack and Floci both appear | Choose one default service, `floci:4566`. Probe each pinned API. A replacement must pass the same suite. | M02, V04–V05 |
| Two API paths, different host ports, event IDs reused across apps | Use `127.0.0.1:8080`, `POST /v1/events` and an opaque `event_ref` for reads. Keep the producer key scoped to tenant and app. | M04, V12–V15 |
| Old sample lacks a payload and assumes the producer can read | Require a payload object and separate ingest and audit credentials. Use the fixture in `4.2` below. | M03–M04, V07–V12 |
| Queue-first diagram risks false acceptance | Commit event, receipt, sequence and both job/outbox intents together in MySQL. Return 202 after commit. | M04, V13–V17 |
| Archive drawn after blockchain or after sealing | Archive the event immediately after acceptance. Archive the manifest independently after sealing. Neither waits for RPC. | M06–M09, V28–V31, V38 |
| Worker order, queue order and producer time disagree | Allocate contiguous partition sequence inside the acceptance transaction. Process the next sequence under a database lock. A gap blocks that partition's integrity work only. | M04–M06, V16, V24–V26 |
| A partial batch can wait forever | Persist its deadline. A restartable database scanner seals due partial batches without requiring another event. | M06, V25 |
| Publishing once leaves lost or expired messages stranded | Reconcile all nonterminal stages, including previously published and unclaimed tasks. Use leases, fencing tokens and durable due dates. | M05, V18–V23 |
| DLQ redrive can bypass permissions or repeat a side effect | Separate transport DLQ from business failure records. Require scoped, reasoned replay using the original logical identity. | M05, M09, V21–V23 |
| Every service shares a process or all readiness depends on RPC | Build one image, run separate roles. Preserve an archive execution slot during RPC failure. Only readiness dependencies for that role count. | M02, M09, V03, V38 |
| Hash, mined receipt and verified evidence are conflated | Report local inclusion, provider observation, confirmation policy and verification separately. Recheck stale and reorganized evidence. | M06–M10, V27, V34–V39 |
| Lost transaction response or stale signer | Persist encrypted signed bytes, nonce reservation and hash before broadcast. Check the registry and history before any retry. | M08–M09, V32–V37 |
| Admin activity and exports can escape the audit log | Commit an immutable scoped control event in the mutation transaction. Record export authorization before releasing bytes. Avoid recursive logging. | M03, M10, V10, V43 |
| Tenant suspension could strand accepted work | Revoke user access, preserve accepted evidence and process it through narrowly scoped service roles. Hold deletion separately. | M03, M07, V09, V31 |
| Data expiration can invalidate historical proofs | Version retention, separate payload from commitment metadata, handle holds and preserve verifiability limits. No automatic purge by default. | M07, V31, V51 |
| Mutable encryption, configuration and authorization can change history | Freeze schema, canonical bytes, proof version, policy snapshot and destination identity. Apply current access rules on every read. | M01, M04, M07, V11, V30 |
| Private connectivity and identity are absent from the local-to-cloud transition | Qualify ingress, DNS, identity, egress, regional keys, backups and administrative access in staging. | M12–M14, V54–V61 |
| Standby may miss an accepted event or a complete sealed batch | Compare producer receipts, primary recovery records, replica, versioned objects and registry. Quarantine divergent partitions before resuming writes. | M14, V58–V62 |
| DNS change alone cannot fence writers | Require independent authorization plus proof old writes, signing and broadcast are disabled. If uncertain, remain closed. | M14, V59–V62 |

### Dependency direction and runtime flow

- **Inbound adapters** translate Flask REST, Jinja forms, Click commands, queue deliveries and scheduled triggers into typed commands. HTTP is the initial producer integration. All entry points call the same scoped use cases.
- **Application services** enforce authorization, orchestrate transactions and call ports. **Domain code** owns values, invariants, state transitions, canonical input rules, chain calculations and verification logic. No cloud clients, HTTP requests, ORM sessions, clocks or implicit global scope in the domain.
- **Outbound ports** cover the unit of work, scoped repositories, object archive, queue, clock, IDs, identity, configuration, secrets, data protection, signer, network registry, domain events, notifications, telemetry and writer authority. The composition root supplies concrete implementations.
- **Synchronous path.** Authenticate, authorize, validate, canonicalize, commit and respond. No queue, archive, proof, alert or analytics call in this transaction. Required authentication, configuration, encryption and writer authority must be available or safely cached according to policy.
- **Asynchronous path.** Relay publishes reference jobs. Event archive and ordered integrity run independently. A sealed batch creates manifest archive and anchor jobs in one commit. A reconciler recovers abandoned work, checks proof history and drives due work. Search and status read durable projections. Failure in an optional event bus cannot erase the original work.


<a id="contracts"></a>

## 4. Implementation contracts

### 4.0 M01 architecture baseline

The architecture below is the local reference profile selected in
`DECISIONS.md`. It is a design contract; components and infrastructure are
not claimed to exist until their milestone evidence is recorded.

**Storage and runtime adapters.** MySQL 8/InnoDB is authoritative for tenant
grants, accepted event bytes and digest, receipts, partition sequence, job
state, attempts, transactional outbox, sealed membership, manifests and
status. Event and receipt data are append-only; processing state is separate.
Floci at `floci:4566` supplies local SQS-compatible queues and versioned S3
archive objects. Anvil on chain ID 31337 is the local proof target. SQLAlchemy
and PyMySQL, boto3, Web3.py and the signer are outbound adapter choices behind
core-owned ports. MySQL is required for acceptance; queue, object storage and
proof destinations are not called synchronously on the acceptance path.

**Trust boundaries.** The installation operator controls deployment and
configuration. Producer and user credentials establish identity; tenant and
application scope comes from current grants, never an untrusted request field.
The API process cannot administer archive buckets or sign transactions.
Workers receive job references and re-authorize scope against durable records.
Queue messages, provider responses and RPC observations are untrusted hints.
Archive and signer privileges are separate. Recovery promotion requires
independently enforced writer fencing. A single actor controlling the
database, every archive copy and signer remains outside the assurance boundary.

**Transaction boundary.** The application unit of work owns commit and
rollback. Repository adapters may flush constraints but never commit.

| Operation | MySQL transaction contents | External effects | Recovery source |
|---|---|---|---|
| Accept new event | Recheck grant; insert immutable event, receipt, contiguous partition sequence, archive and integrity jobs, and outbox rows | None before commit; return 202 only after commit | Scoped producer key, receipt, jobs and outbox |
| Retry accepted key | Read original digest and receipt; same content returns original result, changed content conflicts | None | Original event and receipt |
| Claim/finish stage | Claim due job with lease/fencing generation; record attempt and stage result/status | Queue or destination call occurs outside transaction | Job, attempt ledger, durable due time and provider inspection |
| Seal batch | Lock partition head; freeze ordered membership and manifest, update stage intents | None in transaction | Sealed membership and versioned manifest row |
| Save anchor intent | Persist validated intent and nonce reservation first; in a subsequent transaction save encrypted signed bytes/hash and job state before broadcast | Sign the saved intent outside SQL; broadcast only the persisted signed result | Intent, nonce ledger, transaction hash, registry and canonical chain history |
| Admin mutation/replay | Change grant or replay state and append scoped control audit event atomically | Queue dispatch follows durable outbox | Grant history, control audit and job ledger |

### Focused runtime views

#### Durable acceptance and independent payload path

```mermaid
sequenceDiagram
  participant P as Producer
  participant I as Inbound API
  participant U as AcceptEvent use case
  participant DB as MySQL writer
  participant W as Archive worker
  participant O as Object archive
  P->>I: Credential + event
  I->>U: Validated command + resolved TenantContext
  U->>DB: Transaction: event bytes/digest, receipt, sequence, archive job, integrity job, outbox
  DB-->>U: Commit confirmed
  U-->>I: Receipt
  I-->>P: 202 + opaque event_ref/status_url
  W->>DB: Claim archive job later
  W->>O: Store exact accepted bytes conditionally
  W->>DB: Persist object version and archive outcome
```

The object archive path is independent of sealing and blockchain availability.
The queue carries references, not raw payloads. Archive failure leaves the
committed event and due job recoverable.

#### Background processing

```mermaid
flowchart LR
  DB[(MySQL jobs + outbox)] --> Relay[Outbox relay]
  Relay --> Q[Floci SQS / SQS]
  Q --> W1[Archive worker]
  Q --> W2[Integrity worker]
  W1 --> S3[Floci S3 / S3]
  W1 --> DB
  W2 --> DB
  W2 --> Seal[Seal manifest]
  Seal --> DB
  DB --> Manifest[Manifest archive job]
  Manifest --> S3
  DB --> Anchor[Anchor job]
  Anchor --> Signer[Signer + Anvil / approved chain]
  Signer --> DB
  Reconcile[Recovery scanner] --> DB
```

Workers claim a durable stage under a lease, verify scope from MySQL, perform
an idempotent external operation, then record its observed result. Archive
and integrity use independent jobs and status. The reconciler finds due,
expired-lease, published-but-unclaimed and uncertain work; queue presence is
never the sole recovery record.

#### Recovery authority and fencing

```mermaid
sequenceDiagram
  participant S as Recovery scanner
  participant DB as Durable records
  participant A as Independent authority
  participant Old as Former writer
  participant New as Candidate writer
  participant P as Providers
  S->>DB: Compare receipts, jobs, attempts, archives and proof observations
  S->>A: Request authority for next epoch
  A-->>S: Deny until former writer is fenced
  S->>Old: Disable writes, signing and broadcast
  Old-->>S: Fence evidence
  S->>A: Verify fence and acquire lease/epoch
  A-->>New: Grant exclusive writer epoch
  New->>P: Resume after data and entitlement reconciliation
```

If fencing or evidence comparison is uncertain, the candidate remains
read-only. Restore alone does not authorize writes. Reconcile acknowledged
receipts, replica state, object versions and registry roots; quarantine
divergent partitions and report gaps before resuming.
The authority must validate enforced denial of the old writer's database,
signer and broadcast access; an acknowledgement from that writer is insufficient.

### 4.1 Repository and code boundaries

Use these paths for a new implementation. If equivalent paths already exist, map them in `ARCHITECTURE.md` and reuse them. Create each file with its first behavior. Never generate an empty tree simply to match this table.

M01.07 decision D10 maps the original `audit_platform` template to
`audit_system` and places core-owned ports within `application/`, as required
by AGENTS.md. Layer responsibilities and frozen v1 formats are unchanged.
The [local profile and support matrix](docs/local-profile.md) distinguishes
selected components, provisional limits, observed tools and pending runtime
qualification; its workload fixture contains no measured service targets.

| Location relative to the repository root | Owner and contents |
|---|---|
| `AGENTS.md`, `CLAUDE.md` if used | Shared coding rules and entry points to this plan. Keep one canonical rule set. |
| `REQUIREMENTS.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `PROGRESS.md` | Product contract, dependency diagram, decisions, execution history |
| `src/audit_system/domain/` | Event, policy, tenant, chain, batch, proof and lifecycle rules |
| `src/audit_system/application/` | Ingestion, query, export, administration, jobs, archive, seal, anchor, reconcile, verify and recovery use cases |
| `src/audit_system/application/ports/` | Typed inbound commands and outbound protocols owned by the core |
| `src/audit_system/adapters/inbound/` | HTTP blueprints, validation models, CLI, UI, queue and timer entry points |
| `src/audit_system/adapters/outbound/` | SQLAlchemy, boto3, Web3.py, signer, identity, config, storage and telemetry integrations |
| `src/audit_system/bootstrap/` | Settings, wiring, application factory, init, process launch and health checks |
| `migrations/`, `contracts/`, `specs/` | Alembic revisions, Solidity/Forge project, OpenAPI, schemas, error codes and immutable test vectors |
| `tests/` | Unit, architecture, integration, contract, concurrency, E2E, security, recovery, performance and upgrade suites |
| `scripts/`, `ops/`, `infra/` | Windows entry points, dashboards, runbooks, Terraform modules, environment roots and Helm chart |
| `docs/`, `README.md`, `.github/workflows/` or existing CI | Installation, development, operator guides, test map and repeatable pipelines |

**Reference toolchain.** Use Python 3.12 in Linux containers, Flask 3 with Gunicorn, Click and Jinja, Pydantic at request boundaries, SQLAlchemy 2 with PyMySQL and Alembic, boto3/botocore, Web3.py and Foundry. Use pytest and coverage for Python, Ruff and mypy for static checks, Playwright for browser journeys, Forge for registry tests, Locust for load and Toxiproxy for controlled network faults. Start with pip-audit, Trivy and a secret scanner in CI. GitHub Actions is the default when the repository has no established CI. Check compatible versions and licenses in M02. Add each dependency when its behavior arrives.

**Test the first vertical slice before adding infrastructure features.** For M04, follow one request from the Flask blueprint into `IngestEvent`, through the trusted context and transaction port to the MySQL adapter. Assert the stored event, receipt and two intents, then call the query use case with an auditor credential. Keep a regression test for this path even after workers arrive.

**Python conventions.** Use typed `snake_case` functions for a single transformation or operation. Use `PascalCase` classes for a cohesive stateful responsibility or a use case with dependencies. Prefer immutable typed commands and value objects, keyword arguments where fields are easy to confuse, composition and constructor injection. Keep constructors free of remote work. Use clear guard clauses and named decisions. Split a branch-heavy function when two rules can be tested independently. Start with Ruff C901 at 10 as a review threshold. Avoid arbitrary line-count splits, trivial wrapper classes and blanket exception handling. Document public behavior, invariants, side effects and recoverable failures. Keep unit tests readable. Use the repository's stricter established conventions if present.

**Enforce the boundary.** Test imports in CI. Domain may depend on standard library and approved pure primitives only. Application depends on domain and core-owned protocols. Framework types, Pydantic request models, ORM entities and vendor exceptions end at adapters. Translate each failure into a typed domain/application result. Examples of use-case calls are `ingest(command, context) -> Receipt`, `search(query, context) -> Page`, `claim(job_id, generation, worker) -> Lease` and `verify(event_ref, context) -> VerificationReport`.

### 4.2 Event, retry and HTTP contracts

Use this synthetic example as the first integration fixture. The validated producer key grants exactly `tenant-a/payroll`. The matching auditor is a different principal.

```json
{
  "schema_version": 1,
  "app_id": "payroll",
  "event_id": "evt-042",
  "occurred_at": "2026-12-20T00:00:00Z",
  "actor": {"type": "user", "id": "user-7"},
  "action": "role.changed",
  "resource": {"type": "role", "id": "role-2"},
  "payload": {"enabled": true}
}
```

1. **Request.** `POST /v1/events` uses TLS in deployed profiles, JSON and a scoped bearer service token. In a local loopback-only demo HTTP is acceptable. Require exactly one authorized application. Derive tenant and validate app against current grants. If a tenant is supplied it must match. Treat actor and resource as producer assertions, never as authentication. Bind the authenticated producer separately.
2. **Validation.** Require every field above. Accept an optional matching `tenant_id`. Reject unknown envelope fields, duplicate JSON keys at any depth, invalid UTF-8, invalid Unicode, unsupported versions, naive timestamps and malformed values before persistence. Limit request bytes and nesting before unbounded processing. The v1 fixture profile accepts a JSON object payload with strings, booleans, null, arrays, nested objects and safe integers. Represent high-precision numbers as strings by schema. Reject floats, nonfinite numbers and integers outside ±(2^53 − 1) in v1. Never round silently.
3. **Canonical input.** Bind trusted tenant and app. Normalize `occurred_at` to UTC with exactly six fractional digits and `Z`. Reject finer precision. Preserve the other string values and case. Use an RFC 8785 implementation with conformance vectors on this restricted JSON profile. Hash the full immutable canonical envelope including schema, tenant, app, event ID, actor, action, resource, event time and payload. Exclude receipt fields, delivery metadata, credentials, server time and mutable enrichment. Save the exact UTF-8 bytes and version. Reject prohibited sensitive fields before acceptance. Redaction for display does not mutate accepted content.
4. **Logical key.** Enforce a case-sensitive unique `(tenant_id, app_id, event_id)`. Match the entire canonical content, including changes outside the payload. Authorize before lookup. Reuse the stored schema/canonicalization rules when retrying an older supported version. Store an opaque, globally unique `event_ref` independent of producer IDs. Never look up a bare producer event ID globally.
5. **Receipt.** Return HTTP 202 with an identical immutable body on first success and an authorized identical retry, including after proof completion. Store it with the event. A duplicate indicator can be a response header. Return a status link. Keep live stage statuses out of this stable receipt. A producer must preserve its key and input when the response is lost or ambiguous.
6. **Conflict and uncertain commit.** A changed request for the same key returns 409 and a redacted security record. When the DB connection breaks at commit, reconnect to the authoritative writer and resolve the scoped key before reporting the result. If still uncertain, return a retryable 503 with correlation ID and same-key retry guidance. Never invent a receipt or perform an unguarded second insert.

Example response with illustrative opaque identifiers and times. Generate real values in the test harness and compare them across retries.

```json
{
  "event_ref": "e_01EXAMPLE",
  "receipt_id": "r_01EXAMPLE",
  "event_id": "evt-042",
  "app_id": "payroll",
  "accepted_at": "2026-12-20T00:00:01.000000Z",
  "acceptance": "ACCEPTED",
  "status_url": "/v1/events/e_01EXAMPLE/status"
}
```

| Interface | Contract and minimum authorization |
|---|---|
| `GET /health/live`, `GET /health/ready` | Minimal process status and role readiness. Restrict detailed dependency diagnostics to operators. |
| `POST /v1/events` | `event:write` under one current grant. REST, CLI and optional event adapter share the same ingestion command. |
| `GET /v1/events`, `GET /v1/events/{event_ref}` | `event:read` with tenant, app and field policy. Full payload requires a separate grant. |
| `GET /v1/events/{event_ref}/status` | `event:read`. Independent acceptance, archive, manifest, provider and verification outcomes, last checked time and safe reason. |
| `GET /v1/events/{event_ref}/proof`, `POST /v1/events/{event_ref}/verify` | `proof:read` and `proof:verify` respectively. Return scoped inclusion material or pending state. Rate-limit checks. |
| `GET /v1/events/{event_ref}/archive` | `archive:read` plus payload permission. Server fetches the exact version and checks scope and digest. |
| `POST /v1/exports` | `event:export` and read rights. Reuse search filters and projection. Return a bounded CSV or a documented limit error. |
| `/v1/admin/tenants` and `/v1/admin/tenants/{tenant_id}/…` | List/create tenants for platform role. Scoped commands for status, applications, grants, memberships, credential rotation/revocation, policies and holds. Enumerate verbs and schemas in OpenAPI. |
| `GET /v1/ops/jobs`, `GET /v1/ops/jobs/{job_id}`, `POST /v1/ops/jobs/{job_id}/replay` | Scoped inspection or explicit replay permission with reason and expected state version. No payload, raw signed message or credentials. |
| `/login`, `/logout`, `/events`, `/admin`, `/ops` | Browser sessions, CSRF protection for mutation, server-enforced permissions and escaped output. |

Use a consistent RFC 9457 problem response with stable code, safe detail, correlation ID and field locations. Distinguish malformed syntax (400), missing/invalid credentials (401), denied action or forged scope (403), inaccessible object (404 as for absent), changed duplicate or stale version (409), oversized body (413), wrong media (415), schema/selection error (422), throttling (429 with retry guidance) and unavailable mandatory dependency (503). Return a successful status document for an accepted event whose proof is pending. Conceal stack traces, raw input, object keys and provider internals.

**Worked status example.** The archive succeeded but the RPC provider timed out after submission. The auditor requests the status URL from the receipt. The original receipt remains unchanged. The agent must produce the following distinctions in the API, UI and CLI.

```json
{
  "event_ref": "e_01EXAMPLE",
  "acceptance": "ACCEPTED",
  "event_archive": "ARCHIVED",
  "manifest_archive": "ARCHIVED",
  "local_evidence": "SEALED",
  "provider": {
    "state": "RECONCILE",
    "outcome": "UNKNOWN",
    "reason": "RPC_TIMEOUT_AFTER_SEND",
    "last_checked_at": "2026-12-20T00:01:00.000000Z"
  },
  "verification": {
    "state": "INDETERMINATE",
    "checked_at": "2026-12-20T00:01:00.000000Z",
    "policy_version": "local-v1",
    "evidence_source": "database-and-local-rpc-observation",
    "local_inclusion": "VALID",
    "canonical_receipt": "UNKNOWN"
  }
}
```

Recover by reading the saved attempt. Once the receipt and current mapping agree with the canonical block and the policy is met, update provider state to `CONFIRMED`. Update verification to `VERIFIED` only after the individual evidence checks pass. Retain the unknown observation in history.

### 4.3 Roles, scope and lifecycle

| Principal | Allowed within explicit scope | Denied by default |
|---|---|---|
| Installation operator | Bootstrap the first admin, deploy, back up and restore through audited procedures | Routine access to customer content |
| Platform administrator | Create, provision, suspend, resume and retire tenants, assign initial tenant administrators | Implicit event, proof, archive or CSV access across tenants |
| Tenant administrator | Own tenant's memberships, apps, grants, service credentials, retention and policy | Another tenant, platform roles or ungranted payloads |
| Producer | Submit and retry for its granted tenant and app | Search, export, replay, admin and arbitrary app choice |
| Auditor | Granted search, status and inclusion evidence | Export, payload, archive or re-verification unless separately granted |
| Recovery operator | Inspect failures, reconcile, replay identified jobs with reason under assigned scope | Changing event bytes, root, tenant, job identity or proof history |
| Runtime worker | One stage against a trusted DB job and allowed service identity | Authority from unverified message fields or a user's expired credential |

Tenant lifecycle is `PROVISIONING → ACTIVE ↔ SUSPENDED → RETIRED`. Activation needs policy, administrator and valid app grant. Suspension blocks ordinary access and new requests, stops active sessions, and preserves lawful processing of committed work. Recovery administration uses a separate restricted permission. Resume requires an explicit status change and new grants where revoked. Retire via audited offboarding. Never reuse identity or silently reactivate old credentials. A security hold can halt affected background processing separately. Preserve pending jobs and explain why.

Resolve `TenantContext` from authenticated subject, active tenant, permitted apps, role, scope, authorization version and request ID. Multi-tenant users select one validated membership per operation. Every repository method, export, proof, cache key, object and replay must bind that scope. Global scanners can enumerate opaque due IDs only through restricted service ports. Rehydrate the scoped row and check the job's owner and purpose before work. Prefer a separate permission for each additional data projection.


### 4.4 Persistence model and transaction boundaries

Use InnoDB, UTC microsecond times, immutable internal IDs, bounded case-sensitive external IDs, explicit collations and UTC database time for leases. Persist canonical bytes separately from any parsed search projection. Adopt composite unique keys on parent records so tenant and app scope are enforceable through foreign keys. Do not rely on a default query filter alone.

| Logical tables | Required invariants and access paths |
|---|---|
| `installations`, `tenants`, `applications`, `tenant_app_grants` | Stable installation, tenant and app identities. Unique tenant/app grant. Status, version, activation and retirement metadata. |
| `principals`, `memberships`, `role_grants`, `service_credentials`, `sessions` | Unique issuer and subject, scoped roles and grants, key ID, secret verifier, expiry, revocation, rotation and security version. |
| `policy_versions`, `holds`, `admin_audit`, `export_audit` | Append-only decisions with actor, target, reason, time, correlation, outcome and safe change summary. Explicit installation or tenant scope. |
| `audit_events`, `receipts`, `event_content` | Unique producer tuple and unique event reference. Trusted actor reference, content digest, immutable envelope bytes, receipt, partition sequence, policy and schema versions. Resource/action/time indexes. Split content so approved expiration can retain a minimal commitment. |
| `partition_heads`, `chain_entries` | Key by installation, tenant, app, partition scheme and partition. Separate last accepted, last chained and last sealed positions. Unique sequence and one link per event. |
| `jobs`, `outbox`, `job_attempts`, `failures`, `replays` | Unique logical stage plus subject key. Dispatch generation, due time, attempt count, lease token, lease expiry, row version, retry class, delivery ID and immutable attempt history. Index state and due time, expired leases and unsent dispatches. |
| `batches`, `batch_members`, `manifest_bytes` | One open batch per partition, for example through a head pointer. Immutable sealed range, ordered membership, leaf count, proof parameters, payload digests, Merkle root, opaque key and manifest digest. Unique member position and event membership. |
| `archive_receipts` | Unique kind and scoped subject. Frozen destination, object key, version, digest, verification time, encryption key reference, retention and independent state for payload and manifest. |
| `chain_deployments`, `signer_nonces`, `nonce_reservations`, `anchor_attempts` | Chain fingerprint, contract, code hash, authorization and signer. One nonce reservation per network/signer/nonce. Replacement attempts link to the same reservation. Unique transaction hashes and append-only observation history. |
| `proof_observations`, `verification_reports` | Batch, provider, block height/hash, receipt status, observed root, policy, canonicality, verification scope, time, evidence digest and supersession reason. |
| `notification_outbox`, `delivery_attempts`, `recovery_runs` | Durable redacted notification intent, delivery status and operator drill evidence. Keep notification retries separate from evidence work. |

Add scoped foreign keys for every child. Avoid cascading deletion of events, proof attempts, history and active jobs. Add search indexes beginning with tenant and app, then time and a unique tie-breaker. Check actual plans for filtered queries. Use a least-privilege identity for migrations, app, relay, workers and read-only diagnostics respectively. Separate mutable status projections from append-only facts. Explicitly test rollback, FK enforcement, transaction isolation, bounded lock retries and connection reset.

**Commit units**

| Unit | Rows that must succeed or fail together |
|---|---|
| Provision or change access | Expected-version change, authorization/session invalidation, immutable privileged action and any downstream audit intent |
| Accept | Recheck grant/status under concurrency control, bind key, allocate partition sequence, event bytes, receipt, initial status, `ARCHIVE_EVENT` and `CHAIN_EVENT` jobs with dispatch intents |
| Publish | Claim ready dispatch in one short transaction. Publish outside it. Persist broker acknowledgement guarded by the claim token in a second transaction. |
| Advance chain | Lock scoped head, validate next sequence, insert link and membership, advance head, record completion and durable seal trigger |
| Seal | Lock open batch, freeze ordered range and manifest, assign exactly one batch key, commit root, advance sealed position and enqueue `ARCHIVE_MANIFEST` and `ANCHOR_BATCH` independently |
| External work | Persist intent and claim, perform I/O outside SQL transaction, reconcile ambiguous outcomes, then conditionally store receipt and completion or retry with successor intent |
| Failed work or replay | Versioned job transition, failure or replay record, actor/reason, next dispatch when allowed, audit and alert intent |
| Export | Authorize and write start record before any bytes. Write terminal outcome separately. Crash recovery reconciles abandoned starts as interrupted. |

A failed sequence allocation must roll back with the accepted event. Use a fixed lock order for tenant/app grant, partition and batch rows. Guard every transition with an expected version or lease token. Reject a stale worker's write even if its network call eventually returns. Database fencing alone does not undo an external effect. Conditional writes and registry checks protect that boundary.

### 4.5 State and recovery contract

The versioned role/permission catalog and lifecycle edges are executable
specification fixtures in `specs/fixtures/v1/permissions.json` and
`specs/fixtures/v1/transitions.json`. See `specs/README.md` for their guard,
transaction, retry and terminal-state interpretation. Static fixture checks
do not substitute for runtime authorization or concurrency verification.

| Dimension | Allowed progression and meaning |
|---|---|
| Acceptance | Absent until commit, then `ACCEPTED` with immutable receipt. A downstream failure cannot revoke acceptance. |
| Event archive | `PENDING → WRITING → ARCHIVED` after version and digest verification. Branch to `RETRY_DUE`, `FAILED` or `QUARANTINED`. Use `EXPIRED` only for an authorized lifecycle action. |
| Manifest archive | `WAITING_FOR_SEAL` then its own archive lifecycle. Never delay event archival for sealing. |
| Local evidence | `WAITING_FOR_SEQUENCE → CHAINED → SEALED`. Gap, corruption or scope conflict holds the affected partition. |
| Provider | `WAITING_FOR_SEAL → READY → SIGNED → SUBMITTED → MINED → CONFIRMED`. Unknown delivery enters `RECONCILE`. A changed canonical block enters `REORGED`. Keep stale or failed observations in history. |
| Verification | `PENDING`, `LOCAL_VALID`, `VERIFIED`, `MISMATCH`, `INDETERMINATE` or `EVIDENCE_EXPIRED`. Return checked components, evidence source, policy, checked time and freshness. |
| Scheduler | `READY → LEASED → DONE`, or `RETRY_DUE → READY`, `PARKED` for exhausted or permanent failures, `HELD` for safety review. Replay opens a new execution generation, preserving the logical key. |
| Dispatch | `PENDING → LEASED → SENT`. A sent dispatch proves broker acknowledgement only. Job completion is a separate fact. |

**Queue rules.** Standard at-least-once queues suffice because the database enforces sequence. Provision stage queues for integrity, sealing, event archive, manifest archive, anchoring, reconciliation and alerts, with corresponding DLQs. Use envelope `{version, job_id, stage, dispatch_generation, correlation_id}`. Treat all fields as untrusted pointers. Authenticate the runtime, validate type, version, stage and current generation, then load tenant and subject from the job. No customer payload, secret or signed bytes on the queue. A terminal redelivery can be acknowledged after durable state verification.

**Claim and retry.** Claim eligible work with short indexed locking reads, use `SKIP LOCKED` only for independent ready rows. Compare and swap a monotonically increasing lease token. Renew before expiry and extend message visibility as needed. On lost lease stop issuing effects. Commit outcome or next due time plus dispatch intent before delete. Duplicate delivery while another worker holds a live claim cannot bypass that claim. A sweeper checks unsent, expired, sent-but-unfinished, stale signed and overdue batches on startup and periodically. Reconstruct from durable rows after queue loss. Never re-open every terminal row.

**Provisional local parameters.** Put these in a typed, validated settings profile, override with scoped policy where appropriate, and publish actual limits in OpenAPI and the installation guide. Service objectives require measurement and agreement.

| Parameter | Initial local value and constraint |
|---|---|
| Body, nesting and identifiers | 256 KiB request, maximum depth 16, 1–128 characters for identifiers. Reject control characters and path separators in identifiers. |
| Search | Default 50, maximum 200 rows, maximum 31-day window, opaque scoped cursor for 15 minutes |
| CSV | Synchronous, at most 5,000 rows and 10 MiB encoded output. Reject an excess before sending data. |
| Partition | One per tenant/app under scheme 1, partition 0. Changes start an explicit new epoch. |
| Seal | 100 events or 30 seconds since first durable membership, whichever comes first. A test clock can force a partial batch. |
| Claim / visibility | 30 s database lease, 10 s renewal, 60 s queue visibility, independent bounded I/O timeouts. Exercise slow calls. |
| Retry | Up to 8 failed processing attempts per generation. Full jitter from zero to min(300 s, 2^(attempt−1) s). Persist next due time. Use a bounded provider poll cadence, distinct from failed work. |
| Sweeper | Every 5 s locally, indexed pages of 100. Rate-limit revival of stale sent work with a configurable grace interval. |
| Local confirmation | Chain ID 31337. Require two canonical blocks counting the inclusion block. Explicitly mine the extra block in fixtures. Configure deployed finality separately. |
| Deletion, real recipients, live signing | Disabled in local defaults. Test lifecycle only in disposable data. No universal retention period. |

### 4.6 Proof format v1 and independent check

M01.05 freezes this profile in `specs/canonicalization-v1.md`,
`specs/proof-v1.md` and `specs/fixtures/v1/vectors/`. The standalone Node
reference and independent Python/library checker must agree on expected bytes,
digests, chains and inclusion paths. These are specification-level checks;
runtime provider verification remains a later milestone gate.

Use established libraries for RFC 8785, SHA-256 and Ethereum transaction handling. Version the evidence format as a project protocol. Freeze vectors before processing real events. `H` returns 32 raw SHA-256 bytes, `||` means byte concatenation, `u64` means unsigned big-endian eight bytes, and `J` is the canonical UTF-8 encoding from 4.2. Hex is display only. Each leading `0xNN` is one byte.

```text
D_i    = H(J(trusted normalized envelope))
S      = H(J([installation_id, tenant_id, app_id, scheme_version, partition_id]))
C_0    = 32 zero bytes for a new partition
C_i    = H(0x01 || S || u64(i) || C_(i-1) || D_i)
leaf_i = H(0x00 || C_i)
parent = H(0x02 || left || right)
```

Start at sequence 1. Order leaves by increasing sequence. Promote an unpaired last leaf unchanged at each level. A single leaf is the root. Forbid empty batches. Preserve each sibling's side, leaf index, tree size and level for unambiguous verification. Persist a randomly generated opaque 32-byte batch key once, independently of tenant names. Store start and end sequence, previous head, terminal head, ordered references and digests, scheme and algorithm versions, count, key and root in the immutable scoped manifest. Store its digest separately. Keep provider observations and retry times outside it.

**Reference vector.** Use the event from 4.2 with trusted tenant `tenant-a`, `installation_id = inst-demo`, scheme 1, partition 0 and sequence 1. Inject tenant, normalize its time to `2026-12-20T00:00:00.000000Z` and omit any trailing newline. The canonical fixture is 257 bytes.

```text
D_1    dd6993f7dec3bcffec4657128eac708bf0dbccea3a28e2e47323662f9502c6cd
S      abc7ee15a7e72644321a4549562d9a14f4d4e59b8ee8a08cd5c32c1bb3f39356
C_1    cbfe269a45e10cb10986ee022cb97784f12c5d1c2b7563ea9b9f527ee5535b9b
leaf_1 bdcef96d1df2b6b76a82ea59d6eb341d7425af97a8014b3aa13082172188bd80
```

**Verification boundary.** Recalculate content from authorized stored or provided bytes. Validate scope, sequence, predecessor, inclusion path and expected root. Check the correct network, contract, successful receipt, event, mapping, canonical block and policy independently. An event path proves inclusion. A full continuity assertion requires all links or a separately trusted checkpoint plus the intervening range. A root alone cannot restore missing content or prove the producer told the truth, prove no events were omitted before submission, or authenticate an uncommitted timestamp. A privileged attacker can alter unanchored records. Document the time between commit and independent anchoring, the trust placed in signer, clock and provider, and remaining metadata leakage. Never display a successful full-content verification when bytes are unavailable.

<a id="execution"></a>

## 5. Runtime design and implementation order

### 5.1 Transaction and concurrency rules

Start with one MySQL writer and explicit transaction isolation. Use READ COMMITTED for short state changes with locking reads and uniqueness constraints. Use a bounded consistent snapshot for exports. Test the selected isolation on the exact MySQL build. Prevent stale pooled connections from carrying tenant or transaction state into a new request.

| Operation | Concurrency guard | Crash recovery |
|---|---|---|
| Accept event | Shared authorization lock, exclusive partition allocator, producer unique key | Re-read receipt by key on a new writer connection |
| Revoke access | Exclusive grant update and authorization version increment | Old sessions fail the next current-version check |
| Advance chain | Compare expected predecessor and lock scoped head | Re-read committed link and reject divergent digest |
| Close batch | One durable open pointer and unique range | Recover frozen membership without accepting later members |
| Claim job | Compare generation, state, DB lease expiry and token | Only a new token can continue after expiry |
| Commit external result | Match claim and subject version | Inspect actual object or registry before trying again |
| Replay failed job | Conditional parked-state transition plus reason | Duplicate requests find the same replay record |

Avoid holding the same hot lock for ingestion and proof computation. Keep allocation, chain progress and batch progress in separate rows if contention appears. Freeze membership in a short transaction, calculate outside the lock and compare the frozen range version at seal. Acquire multiple partition locks in sorted order. Never wait on HTTP, S3 or RPC inside a write transaction.

### 5.2 Job protocol

```text
on delivery:
    validate envelope, expected stage and trusted worker role
    load durable subject and authorize its scope
    if terminal or superseded: acknowledge after confirming durable state
    if held or parked: preserve disposition and close obsolete delivery
    if currently leased: defer without executing an effect
    otherwise: atomically claim and commit a new lease token
    inspect existing evidence before any retryable side effect
    run only the stage bound to this job
    in a new transaction compare the lease token and generation
    persist the outcome, attempts and any successor intents
    acknowledge only after that commit succeeds
```

If the outcome commit is unknown, leave delivery recoverable. A stale claimant may report observations to reconciliation but cannot mark work done. Keep dispatch generation separate from processing attempts and operator replay count. Redelivery must never reset a failure budget. Use one retry owner per operation and account for SDK retries within the total deadline.

| Stage | Logical key within scope | Completion evidence |
|---|---|---|
| ARCHIVE_EVENT | Event reference | Verified object version and plaintext digest |
| CHAIN_EVENT | Partition and sequence | Unique committed link and membership |
| SEAL_BATCH | Closed range ID | Frozen manifest, root and two successor intents |
| ARCHIVE_MANIFEST | Batch key | Verified manifest version and digest |
| ANCHOR_BATCH | Deployment and batch key | Durable signed intent followed by observed network outcome |
| RECONCILE | Subject and observation generation | Durable decision or next check time |
| ALERT | Incident ID and transition | Delivery evidence or visible unresolved failure |

An anchor submission can hand off to a durable observation job. At handoff retain the provider state as pending. No transport completion implies provider confirmation.

### 5.3 Archive and verification safety

Store a manifest independently of its object receipt so archiving failure cannot change the proof input. On a conflicting conditional create, compare content and inspect version history. When using randomized client-side encryption, persist the encryption context and immutable ciphertext reference before upload. Retries must identify the same protected content. A storage receipt includes the expected destination version and the digest of the original plaintext.

The verification report must state which claims were checked. A successful path validates membership in a specific root. The chain observation establishes whether that root is currently canonical under the configured policy. Continuity beyond the supplied path requires an independently trusted checkpoint. A missing archive copy does not invalidate an independently verified original, but it must remain visible as a storage issue.

### 5.4 Application and operational limits

Bound every request, list, export, work page and external deadline. Reserve capacity for authentication, health, reconciliation and archive processing. Use queue age and oldest pending database job together. A zero queue length can hide a stopped relay. Compare projected backlog growth with storage headroom before admitting additional work.

- Estimate daily raw storage from measured accepted events per second multiplied by mean canonical bytes and 86,400. Model indexes, attempts, versions, backup copies and retention separately.
- Measure time to drain using backlog divided by sustained completion rate minus arrival rate, with the difference as denominator. When arrivals equal or exceed completions there is no finite recovery estimate.
- Bound total connections by summing process replicas times pool plus overflow across roles. Reserve DB capacity for migrations and emergency operators.
- Set alert thresholds from agreed service budgets. Evidence mismatch, a second active writer or confirmed tenant leakage triggers immediate containment regardless of traffic.

### 5.5 Environment topology

```mermaid
flowchart TD
  X["Private client networks"] --> G["Private DNS and TLS ingress"]
  G --> A["Active site workloads"]
  K["Independent authority"] --> A
  K --> B["Gated standby workloads"]
  A --> D[("Primary MySQL")]
  D -.-> E[("Asynchronous replica")]
  A --> S["Protected archive"]
  S -.-> T["Regional copy"]
  B --> E
  B --> T
  A --> Q["Primary queues"]
  B --> R["Independent standby queues"]
```

Standby connections remain read-only or disabled until fenced promotion. The sites use the same external registry identity. Each has separately gated credentials. Async replication can lose previously acknowledged writes. Production authorization requires an explicit loss budget, retention of producer evidence and a demonstrated recovery procedure.

### 5.6 Construction order and exit evidence

The construction steps and test catalog below are synchronized with the supplied plan so this document can also be used independently. Record changes to shared contracts in both documents in the same revision. The following gates preserve the same IDs as the project plan. Implement each interface together with its first caller and a negative test. The local track covers M00 through M11, offline packaging, isolated recovery rehearsal and local handoff. Keep live staging and deployment results separate.

| Milestone | Prerequisite | Observable exit |
|---|---|---|
| [M00](#m00) | Intended working tree | Known baseline, no lost work |
| [M01](#m01) | M00 | Versioned contracts, examples, decisions and test map |
| [M02](#m02) | M01 | Reproducible Compose stack, migrations, probes, CI and isolated tests |
| [M03](#m03) | M02 | Operator can onboard two tenants and revoke access |
| [M04](#m04) | M03 | A committed receipt survives retries and can be queried |
| [M05](#m05) | M04 | Durable delivery, recovery scheduler, failure ledger and scoped replay |
| [M06](#m06) | M05 | Reproducible chain, sealed manifests and offline inclusion checks |
| [M07](#m07) | M06 | Verified payload and manifest archive with independent recovery |
| [M08](#m08) | M06–M07 | Local registry, persisted signing intent, verifiable receipt |
| [M09](#m09) | M08 | Fault recovery, reorganization handling and reconciliation |
| [M10](#m10) | M09 | Auditor, producer, administrator and operator journeys work |
| [M11](#m11) | M10 | Measured, secured, restorable local release candidate |
| [M12](#m12) | M11 | Customer deployment package and AWS reference staging path |
| [M13](#m13) | Verified M12 staging | Staging security, failover, provider and load evidence |
| [M14](#m14) | M11 for rehearsal, M13 for AWS drills | Single-writer recovery and failback measured |
| [M15](#m15) | Selected release gates | Repeatable installation, upgrade, rollback, handoff and release decision |

**Select the delivery track in M01 and record it.**

- **Local development and evaluation is the default.** Complete M00–M11, M12 packaging and offline validation, M14 isolated rehearsal and M15 local handoff. Use synthetic data, local services, test keys and a development chain. Label unexecuted cloud work explicitly.
- **Customer-operated production.** Also qualify the actual chosen infrastructure, authentication, storage, signer and recovery controls. M12–M14 specify the AWS reference implementation. If the adopter chooses other providers, document equivalent controls, run the same contracts and obtain equivalent deployment and recovery evidence. A laptop emulator is insufficient for a production claim.
- **AWS warm standby.** Execute the full AWS portions of M12–M15 in the approved accounts and Regions. Offline implementation and review may proceed without a live apply. Actual cost, exposure, region, routing, retention locks, funds, and irreversible actions require the relevant operator authorization. No public network, real chain, production account or free cloud assumption is implicit.
- **Optional profiles.** Section 8 gives entry conditions and tests. Default each off. Record a selected profile as required for that release, and an unselected one as deferred with reason. Never silently remove a required capability.

**How to count partial milestones.** Store a result per task and environment. For a local build, mark only the completed offline and local tasks verified. In M12, M14 and M15, keep separate entries for unrun live tasks. In M13 record the reason for deferral. When activating the AWS track later, resume at M12.06, run M13, qualify M14, then repeat M15 on the target candidate. Never infer production approval from a local handoff.

**Scope boundaries.** The organization owns its installation, applications, hierarchy, keys, permissions and retention policy. Examples use synthetic tenants. The framework provides a tenant boundary without prescribing the adopter's business hierarchy. Exclude centralized SaaS tenancy, billing, public raw logs, a general third-party plugin SDK, legal certification and unconditional chain finality from v1. Free distribution does not decide source publication or license. Infrastructure and provider fees are separate.

<a id="m00"></a>

### M00 · Verify the existing starting point

**Inputs** — The owner's intended checkout. **Produces** — A safe inventory and a resume point.

- **M00.01** Confirm the root in PowerShell. Inspect `Get-Location`, `Get-ChildItem -Force`, `git rev-parse --show-toplevel`, `git status --short --branch` and `git diff --stat`. Inspect staged changes too. Check for an unborn branch before requesting log history. Do not print secrets or unredacted remote URLs.
- **M00.02** Inventory the project guidance, source, compose definitions, tests, migration history, CI and existing agent configuration. Note intentional removals. If the folder is genuinely new, initialize only the intended directory when requested. Never reset the old project to match this plan.
- **M00.03** Check installed Git, WSL, Docker client/server, Compose and the chosen coding tool. Record OS, CPU architecture, RAM and free disk for the test profile. A host Python installation is optional when tooling runs in containers.
- **M00.04** Preserve working guidance. Add missing concise guidance, ignore rules and progress tracking when in scope. Ignore secrets, credentials, backups, local state, test outputs and editor caches. Track the sanitized example configuration. Keep one plan at the root.
- **M00.05** Compare existing M00 evidence to this checklist. Mark it verified only if current inspection supports it. List missing prerequisites for M01 or M02 without creating an application during inventory.

**Gate** — V01. Provide the current tree summary and first unfinished task. **Recovery** — If the directory is wrong, leave it untouched. If only Docker is unavailable, finish the document work and flag M02 runtime verification.

<a id="m01"></a>

### M01 · Make requirements executable

**Inputs** — M00, review draft PRD and the six diagrams or the resolutions in section 3. **Produces** — A small set of versioned contracts that later implementations and tests share.

- **M01.01** Put FR-01–FR-14 and their priorities in `REQUIREMENTS.md`. Give each a user scenario, failure scenario, acceptance check and test owner. Preserve open decisions. Map the rows in section 9 to actual test names as they are built.
- **M01.02** Update `ARCHITECTURE.md` with module boundaries, the chosen storage and emulator, trust boundaries, transaction table, runtime adapters and recovery sources. Draw three focused views covering acceptance, background processing and recovery authority. Show the independent payload path.
- **M01.03** Write `specs/openapi.yaml` and versioned event, receipt, error, job, manifest and proof schemas. Enumerate all verbs, identity requirements, statuses, response redaction and idempotency semantics. Add valid, invalid, cross-tenant and incompatible fixtures. Record version compatibility rules.
- **M01.04** Write the role/permission matrix and state transitions in machine-readable fixtures. Specify legal predecessors, transition owner, authorization, transaction, permitted retries and terminal conditions. Include expired, suspended, unknown, held and reorged states.
- **M01.05** Freeze canonicalization v1, proof v1 and the vector in 4.6. Add expected values for key reordering, equivalent offsets, Unicode, odd and even trees, multiple batches and altered content. Use an independent implementation or established reference for expected outputs.
- **M01.06** Threat-model producer, browser, operator, queue, database, archive, signer, external RPC, recovery site and build chain. Describe who could lie, read, modify or delete data, which protections apply before and after anchoring, and how each harmful outcome will be detected.
- **M01.07** Establish the decision log below, selected profiles, local performance fixture and support matrix. Document approved values versus local defaults. Verify that no unresolved production choice blocks safe local work.
- **M01.08** Check the examples against schemas and route/role tables. Review the complete flow for one successful event, conflicting retry, revoked user, failed destination and DR gap. Record inconsistencies as corrections before coding the affected interface.

| Decision | Local default or deliverable | Decision required before |
|---|---|---|
| D01 Scope and rights | Free and self-hosted. Source publication and license undecided. | Distribution or public repository publication |
| D02 Stack and compatibility | Python 3.12 container, Flask 3, SQLAlchemy 2, supported MySQL 8 release, Floci and Anvil. Pin compatible patches and digests in M02. | Dependency lock and each supported upgrade |
| D03 Tenant and human identity | Scoped tokens, local user sessions, role matrix, isolated admin. | Real onboarding, federation and MFA |
| D04 Data contract | Sections 4.2–4.6, time limits, CSV policy and proof vectors | First persistent events or format migration |
| D05 Privacy and retention | Reject prohibited fields, no automated purge, preserve holds | Real customer data, archival locks or destructive retention |
| D06 Proof target | Development chain only by default. Record chain identity, registry, confirmations, signing controls and provider trust. | Any external chain or operator-funded transaction |
| D07 Capacity and failure budgets | Measure response, backlog, storage, throughput, recovery and cost | Production sizing or public performance statements |
| D08 Deployment and DR | Single local installation. Define approved Regions, residency, backup destinations, independent authority, RPO/RTO and identity recovery. | Live infrastructure or failover |
| D09 Release ownership | Named release operator, security contact, support window, escalation and patch process | Customer release |

**Gate** — V01, V11 and V26 at the specification level. Examples and expected outcomes are reviewable. Runtime checks remain pending. **Recovery** — Version previously consumed formats. Never silently change their meaning.

<a id="m02"></a>

### M02 · Build the runnable local foundation

**Inputs** — M01 contracts. **Produces** — A reproducible development stack and a test harness from a clean checkout.

- **M02.01** Check lifecycle support, licenses and OS/architecture compatibility of the selected images and libraries. Verify pinned MySQL features against the intended RDS family. Lock Python direct and transitive dependencies, build tools, Foundry/compiler and container digests. Record upgrade procedure. Use one package manager and a reproducible frozen install.
- **M02.02** Create `pyproject.toml`, the lock, minimal package and bootstrap entry points, a Flask application factory and Gunicorn process. Add the architecture import test, typed settings validation and a consistent error boundary. Build a multi-stage non-root application image, a test target and a restricted tools target. Keep compilers, dev keys and secrets out of the runtime image.
- **M02.03** Define one Compose project per environment using the service table in section 6. Add named volumes, private service networking, liveness checks, health timeouts, shutdown grace, log rotation and local-only port bindings. Ensure application restarts are possible during downstream outages. Use actual health probes instead of startup sleeps.
- **M02.04** Implement explicit environment profiles and fail-closed validation. Pin local AWS SDK endpoints and test credentials, disable metadata credential lookups and live fallback, enforce Anvil chain identity and restrict runtime egress. Provide `.env.example` and implement `scripts/configure-local.ps1` as described in 6.2. Generate untracked application/session and DB secrets for development. Prove missing config cannot select production.
- **M02.05** Implement Alembic baseline, migration lock, separate schema and runtime users, readiness schema check, bounded DB pool, connection cleanup and UTC settings. Verify database durability settings and record the limits of Docker volumes. Init must be repeatable and fail on incompatible state.
- **M02.06** Add a capability probe suite for Floci SQS visibility/redrive, S3 conditional and versioned reads/writes, SSM, Secrets Manager, KMS test key round trips, EventBridge routing, scheduled triggers and SNS to SQS. Include concurrent conditional creates and restart persistence. Do not assume emulator parity.
- **M02.07** If an emulator feature fails, capture the exact operation and version. Try a compatible pinned build or a single replacement adapter for that service. A contract double can unblock unit work only. For mandatory S3 conditional semantics, use a compatible implementation and rerun the real contract before claiming M07. For optional routing, keep the DB scanner functional and identify the unverified feature.
- **M02.08** Add `init` with a persisted bootstrap version ledger. Start with migrations and capability checks. Add tenant seeding in M03, queues in M05, storage in M07 and contract deployment in M08. Give the init service an explicit executable entry point that accepts the later `--seed-demo` option. Separate disposable test data from normal initialization. Running twice must preserve users, keys, messages, objects, nonces and deployment identity.
- **M02.09** Add `/health/live` and `/health/ready`. Liveness checks process responsiveness. Ingest readiness checks valid configuration, required credentials, schema and writable authorized DB access. Add writer authority when enabled. Report optional failures in restricted diagnostics. Relay and worker health is per responsibility.
- **M02.10** Implement `scripts/check.ps1` per section 6, reusable test fixtures, deterministic test clock, per-run project isolation and redacted reports. Implement a CI pipeline with formatting, lint, type, import, unit, contract, migration and smoke jobs. Require nonempty suite collection and truthful skip reporting. Do not pass live secrets into untrusted builds.
- **M02.11** Run a clean build, health probes, second init, restart and deployment-from-lock exercise. Write exact commands, expected success, troubleshooting, ports and resource needs in `README.md`. Check from a fresh directory as well as the original checkout.

**Gate** — V02–V06 and the implemented portions of V49. `./scripts/check.ps1 -Milestone M02` passes in a clean environment. **Recovery** — Retain volumes and diagnostic evidence, revert only the faulty image or configuration, and rerun init under its lock.

<a id="m03"></a>

### M03 · Implement installation, identity and tenant administration

**Inputs** — M02, role table and D03. **Produces** — Scoped administration through CLI and API with durable control audit.

- **M03.01** Add tenant, identity, app, membership, grant, policy, session, credential and control-audit migrations. Add unambiguous uniqueness, composite scope constraints, status versions and creation/rotation timestamps. Test two tenants sharing app and event names.
- **M03.02** Build an interactive one-time bootstrap command. Require installation ownership, refuse duplicate initialization, return a protected first-login path and log the bootstrap action without a secret. Provide a separate audited recovery procedure when access is lost.
- **M03.03** Implement typed authorization and scoped repository contracts. Require explicit capabilities and resource scope on every use case. Recheck versions during writes. Add controls against role self-escalation, removal of the final usable administrator, stale sessions and concurrent grant changes.
- **M03.04** Implement create, provision, activate, suspend, resume and retire operations. Register applications, grant app access, add or remove memberships, configure policies and quotas. Design idempotent administration requests with expected-version conflicts. Keep role logic shared across HTTP, CLI and later UI.
- **M03.05** Generate high-entropy service secrets once, store key ID and a secure verifier, support expiry, a bounded rotation overlap, immediate revocation and rate limiting. Verify with established libraries. Store human passwords using a maintained password-hashing library where local login is enabled. Never use producer credentials as browser login.
- **M03.06** Implement login/logout, server-side session lifecycle, session ID renewal, idle and absolute expiry, secure cookie defaults, CSRF controls and authorization-version checks. Support loopback-only development cookies via an explicit local setting. Prepare OIDC mapping behind a port.
- **M03.07** Write immutable admin audit events atomically with mutations, including scope, authenticated actor, command key, reason, time and outcome. Capture denied attempts safely outside rolled-back transactions. Keep an installation-level audit scope for operations before a tenant exists. No recursive event generation for recording the audit itself.
- **M03.08** Add opt-in synthetic fixture initialization for `tenant-a/payroll`, `tenant-a/hr` and `tenant-b/payroll`, with distinct producer, auditor, tenant admin, scoped recovery operator and platform administrator credentials. Deliver secrets to a restricted local fixture store. Test normal, wrong-role, same-tenant wrong-app and wrong-tenant access.
- **M03.09** Expose operator CLI commands with safe prompts and machine-readable exit codes. Document bootstrap, onboarding, key replacement, suspension, session invalidation, offboarding and emergency account recovery. Confirm access changes immediately affect warm caches and active sessions.

**Gate** — V07–V10. A revoked key fails without a restart. A failed privileged mutation cannot appear successful. **Recovery** — Restore access through a separate audited recovery identity, revoke any exposed fixtures and preserve the original audit entries.

<a id="m04"></a>

### M04 · Deliver the first usable ingestion and search slice

**Inputs** — M03 and the v1 event contract. **Produces** — A real API and SQL workflow with two durable work intents, even while all background services are stopped.

- **M04.01** Add event, canonical content, receipt, partition, job and outbox tables in a backward-compatible migration. Pre-create or transactionally initialize the partition head. Enforce uniqueness for producer key, event reference, partition sequence, logical stage and dispatch generation. Add read indexes now.
- **M04.02** Implement request-size checks, authenticated context binding, strict parsing before Pydantic can discard duplicates, semantic validation, field classification, RFC 8785 encoding and digesting. Add clock and ID ports. Validate Unicode and timestamp edge cases against the frozen vectors.
- **M04.03** Implement a scoped `IngestEvent` use case with a single unit of work. Reconfirm active grant under the agreed locking policy. Serialize sequence allocation per partition, insert immutable event and receipt, create two durable jobs and their initial dispatch rows, then commit. Return only the stored receipt.
- **M04.04** Implement duplicate handling at the actual database boundary. On concurrent unique-key conflict roll back the losing transaction before a fresh scoped lookup. Compare canonical versions and bytes. Respect current authorization even on retries. Use bounded retries for deadlocks. Resolve commit ambiguity as in 4.2.
- **M04.05** Implement POST plus bounded GET list, detail and status. Default search to caller-authorized apps, latest first, with a stable tie-breaker. Return `PENDING` for unprocessed stages. Never let guessed identifiers reveal resource existence. Add the matching CLI producer and read commands.
- **M04.06** Extend control audit so privileged events can enter protected internal evidence processing via durable intent. Use a reserved scope and stable action ID. Do not let an operator audit event create an operator action in return. Backfill eligible M03 records once with a checkpoint.
- **M04.07** Add a synthetic producer example with a durable local pending record, stable IDs, same-key retry on timeout, receipt storage, conflict reporting and configurable post-acceptance retention for DR. Make retention longer than the approved recovery gap if producer replay is part of the deployment's data-loss strategy.
- **M04.08** Demonstrate valid input, identical retry, changed payload, identical producer ID in a second app and tenant, lost connection after commit and rollback before commit. Inspect **one event, one receipt, two primary jobs and two initial dispatch intents** per new business event, excluding control-audit jobs.

**Gate** — V11–V17 and the ingestion portions of V07–V10. No network call to queue, S3 or RPC is needed for this slice. **Recovery** — If the record and both intents are inconsistent, stop new writes to the affected scope, preserve the DB state, identify the failed invariant and repair from verified evidence. A missing HTTP response is never a reason to create a new producer ID.

<a id="m05"></a>

### M05 · Make asynchronous delivery durable

**Inputs** — M04 events, intents and scoped jobs. **Produces** — Working relay, workers, scheduler and recovery CLI. Real stage handlers arrive in M06–M08.

- **M05.01** Add attempt, failure, replay, lease and delivery tables. Version the small queue envelope. Create named queues, per-queue DLQs, access policies, visibility, retention and redrive settings idempotently. Give broker DLQs enough retention for the operating procedure. Smoke-test permissions using the intended role.
- **M05.02** Create the relay process. Claim due dispatches using short transactions and indexed locks. Include lease token and expiry. Publish outside the transaction, handle partial batch responses entry-by-entry, and mark sent only after an acknowledged send. Handle process death on both sides of that update.
- **M05.03** Implement worker startup, bounded polling, stage allowlist, per-stage concurrency, graceful shutdown and DB session cleanup. Verify envelope and durable scope. Ignore obsolete generations and completed jobs. Quarantine invalid pointers with their safe diagnostic fingerprint.
- **M05.04** Implement lease renewal, visibility extension, stale-writer rejection and outcome-before-delete. Persist each transition with a unique attempt identifier. Recover missing delete acknowledgements through idempotent consumption. Test two workers claiming the same logical job.
- **M05.05** Add a backoff classifier for transient, permanent, constraint, ambiguous and safety-hold failures. Set timeouts on every dependency. Persist retry time with jitter and attempt budget. Delay outbox publication until due. Distinguish waiting for a block or a predecessor from failed attempts.
- **M05.06** Implement the reconciler as a scheduled mode of the same image with a database lease per scan/range. Run on startup and periodically. Detect jobs with no dispatch, lost messages, expired claims and stuck stages. Reissue a fenced generation only if no active valid attempt exists. Do not depend on an external scheduler to recover the scheduler.
- **M05.07** Build operator list, inspect, quarantine and replay use cases. Tie broker DLQ records to durable failures, account for malformed or unidentifiable messages, and prevent automatic redrive loops. Replay a parked job only after scope, state, reason and repair checks. Make concurrent replay requests idempotent. Reconciliation comes first for ambiguous external effects.
- **M05.08** Implement a notification outbox. Publish reference-only accepted, sealed, failed and recovered events to EventBridge. Route failures to SNS and an isolated local alert SQS consumer. Check per-entry results and a canary delivery, deduplicate notifications and cap alert retries. Avoid alerts that fire recursively on their own failures.
- **M05.09** Implement deterministic test handlers in a **test-only** profile to prove repeated delivery, lease expiry, recovery and queue deletion. Hold real stages lacking a handler without consuming their budget. Never return a synthetic completion for unimplemented business work. Enable each real queue consumer at its milestone.

**Gate** — V18–V23. A queue rebuilt from durable rows drains every eligible test job once logically. **Recovery** — Pause relay or the affected consumer, retain lease and attempt evidence, correct routing and rerun a bounded reconciliation scan. No blanket purge or bulk unconditional redrive.

<a id="m06"></a>

### M06 · Order events, seal batches and verify locally

**Inputs** — M05, hash specification and reference vectors. **Produces** — Immutable database manifests and an independent local verification path.

- **M06.01** Add chain entries, open batch pointer, membership, sealed manifests and local verification results. Validate head counters, partition scheme and previous commitments. Create a migration that handles existing unprocessed M04 events without changing their receipts.
- **M06.02** Implement the pure byte operations in 4.6. Add fixed vectors, property tests for deterministic replay and an independent checker that does not import the production Merkle builder. Include empty rejection, singleton, odd widths, powers of two and multiple batches.
- **M06.03** Implement `CHAIN_EVENT`. Lock the correct head, recompute and compare the stored digest, require next sequence, append link, update head and membership and finish the job atomically. For later sequences wake the missing predecessor and defer the current job. If the earlier link conflicts or is unrecoverable, hold that partition and alert.
- **M06.04** Persist a stable open-batch ID, first-member timestamp and deadline. At count threshold close membership under the head lock, rolling into a fresh open batch. A scanner closes due partial batches under the same lock and emits a unique `SEAL_BATCH` intent. Recover closed-but-unsealed ranges after a crash. Prevent overlapping ranges and seal in partition order.
- **M06.05** Build the Merkle tree from the frozen range. Persist canonical manifest, digest, immutable key, root, count, range, version and scoped proof index together with both downstream intents. Use a short lock and revalidate membership if calculation occurs outside the lock. A retried seal returns the same bytes and key.
- **M06.06** Implement scoped proof retrieval and offline verification CLI for an authorized event and a trusted checkpoint. Return bounded sibling material without disclosing other events. Verify range continuity separately. Offer an evidence package with version, algorithms, path, sequence, predecessor, root, manifest digest and later provider observations. Include event bytes only for an authorized export.
- **M06.07** Run competing workers with shuffled and duplicated messages, late producer timestamps, an idle partial batch, an interrupted seal and a missing predecessor. Demonstrate unaffected tenant progress. Confirm retries after changing configuration cannot rebuild a sealed root.
- **M06.08** Document proof interpretation, mapping to provider metadata, independent trust inputs and algorithm transition. A new scheme starts with a recorded checkpoint linking the old terminal head to the new epoch. Keep old verifiers available.

**Gate** — V24–V27. The CLI validates historical and current fixtures. Local inclusion is shown as `LOCAL_VALID` until the provider check succeeds. **Recovery** — Rebuild derived indexes from immutable facts, compare manifests byte-for-byte and quarantine inconsistent ranges. Never silently reseal history.

<a id="m07"></a>

### M07 · Archive bytes and enforce lifecycle policy

**Inputs** — M04 payload jobs and M06 manifest jobs. **Produces** — Independently verifiable event and manifest archives.

- **M07.01** Implement an archive port for conditional creation, version-aware retrieval, verification, retention inspection and a separate privileged lifecycle operation. Configure bucket, restrictive access, versioning, encryption and endpoint checks. Persist opaque scoped object paths using stable IDs, for example `v1/{tenant_ref}/{app_ref}/event/{event_ref}` and `…/manifest/{batch_ref}`.
- **M07.02** Implement `ARCHIVE_EVENT` from accepted canonical bytes, independent of sequence progress, sealing or provider availability. Implement `ARCHIVE_MANIFEST` from sealed bytes. Freeze destination configuration and object identity per intent. Keep content digest distinct from ciphertext and storage checksums.
- **M07.03** Create once with a conditional write. On response loss, timeout, precondition error or duplicate delivery, look up the expected version, compare its actual bytes and digest, and adopt a verified existing object. Check delete markers and prior receipts. A mismatch is a quarantine event. Never overwrite or recreate a missing protected version silently.
- **M07.04** Read back the pinned version, verify decoded bytes against the DB commitment and record version, digest, time, encryption metadata and policy. Do not treat ETag as the content digest. Protect archive reads with live authorization and server-derived paths. Deny raw bucket listing and arbitrary path input.
- **M07.05** Integrate scoped SSM parameters, Secrets Manager references, encryption and key rotation. Keep bootstrap roots outside the services they unlock. Exercise local data-key wrapping and re-opening with protected context if using envelope encryption. Keep decryption of historical versions possible. Limit credentials, clear cached secrets on rotation and test unavailable-key behavior.
- **M07.06** Implement policy version, effective date, access projection, classification, optional risk labels and holds. Evaluate lifecycle as a dry-run inventory first. Review overlapping holds, archive locks, job state, evidence dependencies, backups, recovery objectives and tenant retirement. A live hold or unknown policy blocks deletion.
- **M07.07** For enabled expiration, use a version-checked, audited, restartable per-object workflow. Recheck holds immediately before each irreversible operation. Respect the storage provider's retention. Handle DB, versions, replicas, caches and eventual backup expiration. Record partial outcomes. Keep a permitted minimum tombstone or explicitly document when deduplication and verification expire. For the baseline, retain only policy-permitted key, digest and receipt tombstones. With a valid tombstone, an authorized original-content retry returns the historical receipt, changed content returns 409 and neither recreates deleted content. If policy prohibits retaining the tombstone, define and expose the reduced deduplication window before activating that policy.
- **M07.08** Add an inventory reconciler for missing, unexpected, mismatched or inaccessible versions. Reverify selected objects after restart, rotation and restore. Reconcile authorized expiry distinctly from corruption. Demonstrate archive success with all RPC endpoints disabled and an integrity partition held.

**Gate** — V28–V31. Archive and proof can advance or fail independently. **Recovery** — Pause only affected writes, preserve unexpected versions, restore from a verified source into a recovery location, compare hashes and record the repair before updating a receipt.

<a id="m08"></a>

### M08 · Anchor one sealed root on the local development chain

**Inputs** — Immutable batches, stable deployment metadata and a tested archive path. **Produces** — A verifiable local transaction and a recoverable trail of signed intentions.

- **M08.01** Create a minimal Solidity `AnchorRegistry` under `contracts/`. Accept an opaque `bytes32` batch key and `bytes32` root. Store an explicit existence indicator. Authorize writers, separate administration from submission and emit one event on first successful storage. Identical input is a logical no-op. Reject a different root for an existing key. Prevent deletion or modification of anchored history.
- **M08.02** Add Forge tests for unauthorized callers, grant/revoke, administrative transfer, duplicate and conflicting inputs, event contents, arbitrary keys and invariant preservation across call sequences. Compile reproducibly and export the ABI, compiler settings, bytecode identity and an artifact digest. Document the policy for moving to a new contract without invalidating old proofs.
- **M08.03** Extend init to deploy once to a fresh local Anvil installation. Persist chain ID, genesis identity, contract address, deployment transaction and block, code fingerprint, signer reference and approved writers. On restart compare the saved deployment and actual mapping. Refuse silent redeployment against a populated database.
- **M08.04** Implement separate signer, RPC and registry adapters. Keep a dedicated development signer outside source control. Block arbitrary destinations, arbitrary call data, funds transfer and unconfigured networks. Validate contract, method, key, root, fee cap, signer role and writer authority before signing and again before sending.
- **M08.05** Implement the nonce ledger using one exclusive allocator per network and signer. Reconcile provider pending and confirmed counts with all open reservations. Atomically bind a reservation to the immutable batch intent. Reuse that reservation after a crash before signing. Never use an unrelated wallet with the same account.
- **M08.06** Freeze transaction parameters, sign through the adapter, verify the recovered sender and decoded transaction with a maintained library, and persist encrypted signed bytes, transaction hash, nonce, key, root and deployment reference before broadcast. If the save fails or commit is uncertain, resolve it first. Do not broadcast unrecorded bytes.
- **M08.07** Submit the saved transaction. Record the returned hash only if it matches. Separate confirmation polling from signing. Check receipt success, correct contract and event, registry mapping, canonical block hash and configured confirmations. Verify original event inclusion against that root before reporting `VERIFIED`. Record provider evidence and freshness.
- **M08.08** Provide `audit proof inspect` and `audit proof verify` through the CLI, with scoped access. Independently use Cast to read the same registry key, block and receipt. Compare against the manifest and user's individual proof. Verify on-chain application data contains no tenant identifiers, actor, payload or readable event ID.

**Gate** — V32–V34 and V27 against Anvil. **Recovery** — Stop signing on chain identity, key or root discrepancies. Keep archive and ingestion operational if their prerequisites remain valid. Preserve the original registry and history.

<a id="m09"></a>

### M09 · Recover unknown outcomes and survive outages

**Inputs** — M08 and durable attempt history. **Produces** — Recovery decision logic, fault harness and operator runbooks.

- **M09.01** Build a reconciliation pass for `SIGNED`, `SUBMITTED`, `MINED`, `RECONCILE`, `REORGED` and recently confirmed attempts. Read original transaction, receipt, block, current mapping, historical event logs and signer nonce. Treat provider disagreement as unresolved. Record checks without replacing prior observations.
- **M09.02** Implement the decision table below. Separate normal polling budgets, temporary provider failure budgets and operator-held conflicts. Limit RPC concurrency and isolate archive, relay and database capacity from a slow provider. Add circuit breaker, bounded timeouts and recovery probes.
- **M09.03** Gate any replacement by an explicit allowed policy, preserved intent, same signer and nonce, approved fee bound and reconciliation of all existing hashes. Link the replacement to its original. A new nonce after a consumed transaction requires positive evidence, a recorded resolution and a controlled new attempt on the same batch.
- **M09.04** Detect changed block hashes, reorged logs, stale confirmations, unexpected contract changes, lost chain state and provider divergence. Supersede the current verification projection immediately when invalidated. Preserve previous evidence with observation time. Recheck before returning a fresh verification.
- **M09.05** Add fault injection at reservation, signing, save, pre-broadcast, post-broadcast, receipt save, queue delete and lease expiry. Use isolated Docker services, controlled fake clocks, local mining controls and Toxiproxy where useful. Disable test switches in distributed production builds.
- **M09.06** Exercise DB outage, relay kill, queue loss, unavailable archive, unavailable RPC, simultaneous archive/RPC failure and restart in different orders. Reconcile from durable state. Check tenant isolation, no missing accepted receipts, no duplicate logical artifacts and no silent gaps.
- **M09.07** Write operator procedures for paused signing, provider outage, nonce collision, wrong chain, lost archive, backlog, stalled partition, DLQ diagnosis, bounded replay and restoration. Include detection signal, safety checks, exact commands, expected evidence, rollback and escalation.

| Observed condition | Required action |
|---|---|
| Timeout after send or missing reply | Keep outcome unknown. Use saved hash, mapping, receipt and nonce. Never allocate a new nonce simply because an RPC call failed. |
| Pending transaction or too few blocks | Schedule another bounded observation. Keep the signed intent and archive work. |
| Exact root exists but original local receipt is missing | Recover transaction and log evidence independently. Keep verification indeterminate until the required checks pass. |
| No transaction found, mapping absent, nonce demonstrably unused | Re-broadcast the exact saved bytes only under the original allowed policy and a fresh writer check. Otherwise retain the hold. |
| Receipt reverted or signer nonce consumed by another transaction | Inspect revert reason and competing hash. Reconcile the mapping and quarantine unresolved conflicts. |
| Root conflict, provider disagreement or changed deployment | Freeze affected submissions. Preserve evidence, alert and investigate. No automatic rewrite or replacement. |
| Previously confirmed block becomes noncanonical | Set `REORGED`, invalidate current success, locate canonical evidence and reapply the confirmation policy. |
| Exhausted retries | Park the job, preserve the underlying uncertainty, issue durable failure/alert intent and require controlled replay. |

**Gate** — V35–V39, V18–V23 and V28–V30 against real handlers. **Recovery** — Keep unresolved batches held, expose the last observation and resume only from the checked durable intent.

<a id="m10"></a>

### M10 · Finish product journeys, dashboard and export

**Inputs** — M09 and stable public contracts. **Produces** — Complete workflows for producers, auditors, tenant administrators and operators.

- **M10.01** Finalize OpenAPI examples, CLI help, documented exit codes and a Bruno collection or equivalent repeatable HTTP examples. Generate schema compatibility checks. Test unsupported versions, safe errors, missing credentials and request IDs. Ensure every public operation has a positive and a negative example.
- **M10.02** Implement search by app, event ID, receipt, time interval, actor, action, resource and independent processing status. Use parameterized queries and bounded ranges. Define accepted time as the default sort with `event_ref` tie-breaker. Use exclusive UTC upper bound. Bind a protected cursor to subject, tenant, grant version, filter hash, order, cutoff and expiry. Reject cross-scope use and reauthorize every page.
- **M10.03** Document pagination consistency under concurrent inserts and mutable status updates. For exact exports use one bounded consistent read snapshot with the same filter and permission rules. Avoid long unbounded transactions. Test index plans on representative tenant sizes and repeated timestamps.
- **M10.04** Deliver bounded CSV downloads with Python's CSV writer, fixed column order, UTF-8 encoding, escaped separators and neutralized formula-like untrusted fields. Test leading controls, whitespace, formula prefixes, quotes, commas, line breaks and spreadsheet reopen behavior. Keep arbitrary raw JSON payload out of the default CSV. Document transformations and retain separate exact-byte evidence access.
- **M10.05** Validate the entire bounded output before download, including encoded bytes. Audit requester, scope, safe filter digest, start, produced row count, outcome and cancellation. Recheck authorization before releasing output. Set secure attachment names, content type and private no-store headers. Record server completion separately from client receipt. Enforce limits on every entry point.
- **M10.06** Build Flask/Jinja screens for login, tenant selection, search, filter, pagination, event detail, evidence chain, archive status, verification and export. Show pending, stale, denied, expired, retrying, reorged, failed and empty states. Escape content. Use keyboard-operable forms, labels, clear focus, accessible tables and text in addition to color. Bound polling with backoff.
- **M10.07** Build tenant and platform administration pages for provisioning, membership, role, app grant, rotation, suspension, policy, retention and holds. Require reason, expected version and explicit confirmation for sensitive changes. Show an authorized history view with safe change summaries.
- **M10.08** Build operations pages and CLI for queue age, stuck jobs, provider outages, nonterminal batches, failed items, replay history and reasoned redrive. Include a dry-run preview, expected outcome and affected scope. Prevent arbitrary payload edits or forced success.
- **M10.09** Add automated browser journeys and a human accessibility check using distinct browser sessions for the two tenants. Verify navigation, session expiration, CSRF, escaped payloads, logout, disabled credentials, download headers and no stale tenant data after switching. Include command-line parity and copyable demo steps.

**Gate** — V40–V45, V07–V10 and V39. **Recovery** — Disable a faulty export or admin route selectively. Preserve the evidence of prior downloads and changes. Recheck permissions before re-enabling.

<a id="m11"></a>

### M11 · Qualify local operation and recovery

**Inputs** — M10 and selected local profiles. **Produces** — A local release candidate, capacity report, tested backup and working incident response.

- **M11.01** Configure structlog JSON, request IDs, trace propagation across outbox dispatch and delayed retries, low-cardinality metrics and OpenTelemetry. Add an `obs` profile with Collector, Prometheus, Grafana and Jaeger. Keep exporter failure outside the acceptance transaction. Scrub URLs, headers, payloads, query values, secrets and high-cardinality metric labels at source.
- **M11.02** Create dashboards for request count, error class and latency, DB lock waits and pool saturation, oldest unsent intent, stage depth and age, retries, DLQs, gaps, seal age, archive lag, RPC errors, pending proof age, nonce holds, reorgs, verification mismatches, scheduler health, disk and restore freshness. Add a synthetic canary and an independent signal for a stopped monitor.
- **M11.03** Route test alerts to local consumers. Include severity, safe subject reference, runbook and actionable owner. Exercise alert grouping, recovery notifications and alert-path outage. Ensure critical persistence and integrity incidents have a fallback channel independent of the failed data path.
- **M11.04** Run defensive checks on tenant isolation, role changes, malformed requests, hostile display text, stale cursors, session handling, rate/byte limits, secrets, process privileges and retention. Scan source, dependency lock, containers and infrastructure. Generate a software bill of materials and track findings to remediation. Retest fixes.
- **M11.05** Run the workload protocol in section 7 using Locust and real MySQL. Measure acceptance separately from stage completion. Check bounded admission, pool saturation, fair scheduling and disk headroom. Define when backlog growth causes safe 429/503 responses before new commitment. Protect existing jobs and avoid a tenant monopolizing all workers.
- **M11.06** Create a backup command and manifest with quiesced cut, DB schema revision, event and receipt counts, partition positions, versioned objects and checksums, deployment metadata, chain snapshot, policy and key references, config/image versions and open jobs. Encrypt and protect the bundle outside Compose volumes. Ensure historical keys can be restored separately.
- **M11.07** Restore into a separate project and volumes using the procedure in section 6. Verify receipts, unknown outcomes, tenant access, revocations, holds, archive versions, chain history and proof checks. Rebuild queues from DB, measure loss and downtime and prove no interaction with the source environment.
- **M11.08** Test clean installation, restart, upgrade over a populated prior schema, mixed-compatible versions, interrupted migration, supported rollback and roll-forward. Maintain an immutable prior fixture once a release exists. On the first release, exercise at least two migration revisions with seeded data.
- **M11.09** Run the demonstration in section 6 from new instructions without private knowledge. Verify all mandatory tests and selected profiles. Review known limitations and operational budgets with the owner. Publish a sanitized local evidence summary and exact reproduction commands.

**Gate** — V46–V52 plus the local regression suite. V53 qualifies the package built in M12. Record actual targets as measured or pending approval. **Recovery** — If data reconciliation, isolation, restart or restore fails, keep the candidate unreleased. Preserve the failing project for diagnosis.

<a id="m12"></a>

### M12 · Package for an adopter and deploy the AWS reference environment

**Inputs** — M11 and selected track. **Produces** — Reproducible deployment assets, then an authorized private staging environment when selected.

#### Package and validate offline for every track

- **M12.01** Build versioned images for the application roles and a one-shot migration command. Package configuration schema, example values, OpenAPI, change log, software bill of materials, digests, provenance, backup and upgrade tools, bootstrap walkthrough and operator guide. Keep synthetic tenants, test hooks, known keys and emulator endpoints outside the production profile.
- **M12.02** Write an installation questionnaire and preflight command for hostname and TLS, identity, database, queue, object storage, signer, config and secret providers, outbound endpoints, key ownership, quotas, backups, availability, data location and alert recipients. Fail on production settings that resolve to local test defaults. Provide an explicit compatibility matrix and bounded dependency probes.
- **M12.03** Design expansion-first schema releases. Add fields and indexes compatibly, backfill in resumable scoped chunks, compare counts and digests, switch readers, preserve old readers for the rollback window, and remove old fields only in a later release. Version queue messages and workers for mixed versions. Test old jobs and proof formats after upgrades.
- **M12.04** Add `infra/terraform/modules/` and separate environment roots for identity, network, data, workloads, monitoring and standby. Add a Helm chart with common defaults and environment overrides. Pin provider/chart versions. Run formatting, initialization without a live backend, validation, policy scans, chart lint, template rendering and Kubernetes schema checks. Keep live account data lookups out of the offline path.
- **M12.05** Create CI jobs for pull request, nightly resilience, release candidate and controlled environment promotion. Use the same immutable image digest across environments. Separate build from deploy identities, protect deployment environments and keep reviewable plans with no secrets. Provide release notes and an independent clean-install test.

#### Authorized AWS staging path

- **M12.06** Confirm the account, Region, plan, availability zones, service quotas, budget, residency, deploy identity, tags, teardown budget and approved synthetic data. Set encrypted remote Terraform state with locking, version recovery and separate privileges. Review a saved plan and predicted changes before applying the intended environment.
- **M12.07** Provision a multi-AZ VPC with private workloads, isolated database subnets, internal ALB, security groups, enterprise VPN or Direct Connect, Route 53 private DNS and required resolvers. Configure ACM TLS and a reviewed WAF policy where available. Provide service endpoints and tightly controlled redundant HTTPS egress for identity and RPC. Confirm no public workload or database listener.
- **M12.08** Configure ECR replication policy where required, EKS workloads, separate service accounts and Pod Identity roles for API, migration, relay, archive, integrity, signer, reconciler and telemetry. Use restricted security contexts, network policy, requests and limits, topology spread, disruption budgets, health probes and graceful termination. Budget total DB connections across replicas, scale on queue age and keep the exclusive nonce allocator.
- **M12.09** Provision encrypted RDS MySQL Multi-AZ writer and standby, private TLS access, backup retention, point-in-time restore, monitoring and maintenance windows. Verify durability settings, migrations, separate DB principals and reconnect behavior. Use authoritative writer reads for receipts, current permissions and recovery decisions.
- **M12.10** Create stage queues with least-privilege policies, DLQs, encryption and redrive controls. Configure S3 block-public-access, versioning, SSE-KMS, scoped authorization, write conditions, lifecycle and approved Object Lock/holds. Verify retention policy before enabling irreversible locks. Add regional SSM paths, Secrets Manager rotation, key policy and a tested separation between encryption and signing keys.
- **M12.11** Configure adopter OIDC or Cognito federation for humans, explicit issuer, audience or client, token type, lifetime, JWKS rotation, redirect and logout URIs, MFA and emergency recovery. Keep tenant authorization in the database. Test private clients can resolve and reach all required auth endpoints. Preserve service credential behavior independently.
- **M12.12** Configure EventBridge, scheduler, SNS subscribers, CloudWatch signals, CloudTrail, deployment audit and backup monitoring. Authorize the intended recipients before enabling external alerts. Test missing rules, unauthorized writes and delivery failures.
- **M12.13** Deploy in order. Validate infrastructure and secrets, run a single migration job, confirm compatibility, bootstrap the installation, start consumers in a controlled state, start API, then enable the relay and due scans. Use a private synthetic canary and a permitted test provider. Test from the enterprise network and from a denied location.
- **M12.14** Record resource versions, release digest, rendered configuration fingerprint, plan review, network and permission tests, readiness and cost observations. Create a teardown procedure that protects state, keys, objects and backups. Do not execute destructive teardown as a side effect of tests.

**Gate** — V53 and the offline part of V54 everywhere. V54–V55 in an actual staging environment for the AWS claim. **Recovery** — Stop rollout, retain the last compatible workloads and data, restore previous configuration or roll forward the migration. Review any plan that replaces persistent resources.

<a id="m13"></a>

### M13 · Qualify staging under real infrastructure failures

**Inputs** — Verified staging, agreed workload and authorized fault scope. **Produces** — Measured recovery and security evidence for the actual customer profile.

- **M13.01** Define a bounded game day with synthetic fixtures, control operator, stop conditions, alerts, budget and restoration commands. Confirm backups and the last stable release. Route all fault tests to isolated staging resources. Run application contract tests against actual provider APIs.
- **M13.02** Exercise RDS failover, interrupted commits, database credential rotation, pod termination, node drain, disrupted availability zone, private routing, endpoint loss and connection pool recovery. Check ALB health, worker leases, bounded retry load and producer behavior. An AZ failure is handled within the active Region.
- **M13.03** Verify real queue redelivery, DLQs, encrypted object versions, denied reads and writes, KMS access revocation and restore, rotation, locks and legal holds on explicitly disposable data. Confirm a pod's IAM role alone cannot bypass application tenant boundaries.
- **M13.04** Qualify the external signing adapter on an approved development network. For AWS KMS, validate support for the selected EVM-compatible key and maintained transaction library. Confirm signing identity, compatible digest handling, transaction decoding, sender recovery, contract and chain ID, fee cap and role separation. Test disabled key, denied permission and delayed signer. Never export a private key.
- **M13.05** Qualify two independently operated RPC endpoints for the same chain and deployment. Compare finalized or sufficiently confirmed state under the selected network policy. Exercise delayed, missing, throttled and contradictory responses and failed primary routing. Confirm fee limits, low-balance alert and operator pause. Prove an old signer is unable to create a new accepted intent after rotation.
- **M13.06** Re-run tenant isolation, browser, CSV, load, soak, backlog drain, archive outage and provider outage suites in staging. Measure actual restoration time, accepted receipt reconciliation, alarm latency, RDS connections, storage, egress, request and transaction cost per workload unit.
- **M13.07** Restore a selected point-in-time database and versioned archive into a restricted environment. Keep outgoing effects disabled. Verify key access, historical proofs and missing-record reconciliation before releasing the restored target. Check incident escalation and retain the incident timeline.

**Gate** — V55–V58. A local simulation or rendered chart cannot establish this result. **Recovery** — Abort the experiment if loss, cost, identity or isolation thresholds are crossed. Restore the last safe staging configuration and revalidate before rerunning.

<a id="m14"></a>

### M14 · Prove disaster recovery and failback

**Inputs** — M11 for local rehearsal. M13 plus explicit regional scope for an AWS drill. **Produces** — An executable incident runbook with separate recovery measurements for intake, archive, proof and identity.

#### Rehearse before provisioning a standby

- **M14.01** Model two isolated installations with the same restored installation ID, distinct credentials and no accidental network path to the other's data stores. Simulate replication lag with a controlled earlier backup cut, a missing object copy, stale grant, lost queue, a signed transaction missing from the replica and an external registry ahead of the database. Keep a separate trusted producer and receipt ledger.
- **M14.02** Implement a writer-authority port and deny-by-default role switch for API writes, CLI, administrative actions, scheduled tasks, relay, background mutations, lifecycle tasks, signing and broadcasts. Record monotonically increasing epoch, holder, permitted role and validity. Add an isolated recovery mode that permits only recorded repair work. Test a stale holder and an authority outage.
- **M14.03** Define operational fencing. Use an independent strongly consistent authority with conditional ownership transfer, or a manual procedure with provable hard isolation of the former writer. Require short-lived validity, bounded clock error, renewal checks, stale-epoch rejection and cancellation of work on expiry. Test that a cached token or old SQL connection cannot continue writing after transfer.
- **M14.04** Implement a gap report joining expected producer keys and receipts, recovered events and positions, open jobs, manifests, versions, attempts, external roots and observed block evidence. Mark missing, duplicate, changed, orphaned, revoked and uncertain items separately. Test a refused promotion when fencing or critical evidence is incomplete. In the isolated setup, rehearse the entire sequence in M14.10–M14.20 using local equivalents for promotion, endpoint selection, job recovery, rejoining and failback. Record only local evidence. No cloud resources are needed for this task.

**Important limit.** Two independent regional databases cannot enforce mutual exclusion using a flag copied asynchronously between them. A DNS change, a Kubernetes replica count, a cache or a database-local lease alone is insufficient. A previously signed transaction might still land on-chain after an old signer is disabled. Preserve and reconcile those intents before permitting new signatures.

#### Prepare AWS warm standby

- **M14.05** Choose a compatible Region pair, data-transfer boundaries, independent operations location, private network routes, budget, approved loss windows and recovery times. Specify authority availability and a tested fallback if the primary control plane is unreachable. Stop promotion when exclusive authority cannot be proven.
- **M14.06** Provision standby private ingress, network, EKS minimum capacity, immutable images and independent queues/DLQs. Disable intake, consumers, schedules and signing by default. Configure async cross-Region RDS read replica, replica monitoring, target Multi-AZ protection and promotion procedure or an independently restorable backup path.
- **M14.07** Configure S3 versioning and cross-Region replication, checksums, retention and lock support, explicit encrypted-object replication and destination KMS grants. Backfill older objects separately and verify historical versions. Retain independent protected backup copies with tested recovery credentials. Track RDS and S3 lag independently.
- **M14.08** Replicate permitted configuration, images and secret references. Prove both regions can decrypt required historical data. Provision the secondary signer with signing gated. Confirm contract writer authorization, revocation and emergency control work even if one Region is unavailable.
- **M14.09** Qualify identity in both locations. If using Cognito multi-Region replication, verify supported Regions, feature plan, key and issuer requirements, JWKS, token behavior and restrictions on secondary signup, reset and TOTP. Test actual login, MFA and logout. If the chosen IdP cannot meet the requirement, define a tested alternative or report reduced availability. Never reduce MFA to force a pass.

#### Execute the controlled drill in this order

- **M14.10** Detect the incident independently, appoint an incident lead, freeze unrelated releases, record the start time, expected recovery cut and approved scope. Determine if the problem is an AZ outage, Region loss, data corruption or a signer-only failure. Do not promote for a recoverable provider outage.
- **M14.11** Fence the active site. Block ingress writes, background dispatch, administration, DB mutators, signing and broadcast. Drain or terminate active sessions, invalidate credentials or restrict resource access as required, wait out outstanding leases and check direct old endpoints. Obtain evidence of exclusive authority from the independent control path. **If uncertain, halt.**
- **M14.12** Measure the last available consistent point. Compare replica lag, logged positions, sealed ranges, backups and expected receipts. For corruption, choose a known-good earlier point instead of propagating damaged state. Capture a recovery snapshot and promote the validated replica or restore to a new target. Keep ordinary callers out.
- **M14.13** Validate schema, encryption, configuration and current authorization. Reapply known revocations, holds and entitlement changes newer than the replica. Invalidate sessions. If access data freshness cannot be established, deny the affected access until independently reauthorized.
- **M14.14** Compare the database, archives and chain. A sealed root or archived manifest ahead of the DB is evidence of missing history. Hold writes to conflicting partitions, recover the original identities, order and bytes from trusted sources and compare digests. Do not reuse missing sequences, invent receipts or anchor a newly computed conflicting batch.
- **M14.15** Reconstruct only eligible nonterminal jobs into fresh regional queues using a new fenced dispatch generation. Preserve failure records, permanent holds, unknown attempts and retry history. Do not assume in-flight or DLQ messages are replicated. Reconcile existing objects and every open signer reservation before allowing effects.
- **M14.16** Run private health, isolation and synthetic receipt tests. Apply the new epoch and gated routing to the new writer. Verify old cached routes still fail closed. Enable API and archive only for safe scopes. Recover missing producer events using original keys and contents after the authority and scope checks pass. Link any replacement receipt to the original evidence and explicitly report unresolved loss.
- **M14.17** Compare chain identity, deployment, mapping, receipts, hashes, pending transactions, block ancestry and both signer nonce ledgers. Hold affected signing if RPC is down, the contract differs or history remains missing. Resume controlled signing only when independently safe. Recheck authorization, queue drain, lag and alerts under load.
- **M14.18** Record observed RPO using the last demonstrably recoverable cut and individual missing acknowledged records before and after replay. Record RTO from service interruption to each restored user capability. Include detection, fencing, promotion, routing, reconciliation, backlog drain, proof freshness and unrecovered items. Compare with approved objectives and assign corrective actions.
- **M14.19** Rebuild the former primary from the new authority, synchronize immutable objects and configuration, reverse replication deliberately, and verify convergence. Rehearse a planned failback by fencing the current writer, repeating the cutover checks and revalidating old routes. Never reconnect the stale original as a peer writer.
- **M14.20** Repeat with an unreachable old site, excessive lag, backup-only restore, queued poison message, unavailable issuer, unavailable signer, RPC disagreement and unexpected primary return. Keep an exercise calendar with owners. Retest after material topology, identity or evidence-format changes.

**Gate** — V59–V62 at the selected level of evidence. Record local rehearsal and actual AWS results separately. **Recovery** — Before transfer, restore the original site only after proving it is still authoritative. After transfer, keep the promoted site authoritative and use controlled failback. There is no blind DNS reversal.

<a id="m15"></a>

### M15 · Release, operate and hand over

**Inputs** — Verified gates for the selected track. **Produces** — An installable package, evidence index, operation manuals, rollout record and accountable owner.

- **M15.01** Freeze a release candidate by source revision, dependency lock, image digest, migration head, OpenAPI version, evidence-format version, ABI and contract fingerprints. Review diff, threat model, compatibility matrix, distribution rights and outstanding decisions. Assign known limitations to owners with review dates.
- **M15.02** Have a clean environment follow the documented installation from the published artifacts or an offline release bundle. Bootstrap a new admin and tenant without development fixtures. Run the two-tenant demonstration with synthetic data and confirm zero reliance on developer home directories or local-only shared secrets.
- **M15.03** Exercise upgrade, rollback, key rotation and recovery on the candidate. Verify old receipts, signed attempts, archived bytes and inclusion proofs. Check API and queue compatibility. Produce a release evidence index mapping all requirements and V cases to real results, skips and limitations.
- **M15.04** Deliver the README, configuration reference, API and CLI examples, producer retry guide, operator runbooks, deployment topology, user and administrator help, troubleshooting, backup/restore, migration, offboarding and security reporting process. Include a short demonstration script and restore report. For local handoff, rehearse the canary rollback against isolated data, then continue at M15.09.
- **M15.05** For production, obtain release authorization for the precise environment and artifacts. Confirm service owners, incident contact, maintenance window, tested backup, capacity, real policy, compliance review, escalation, risk acceptance and rollback triggers. Record approved thresholds before rollout. Live chain use and associated funds require separate explicit scope.
- **M15.06** Install or upgrade using the reviewed plan. Apply compatible schema expansion once, deploy backward-compatible consumers before producers, verify access and secrets, keep effects gated, run a synthetic canary and test old-client compatibility. Use one writer and one active signer authority throughout the change.
- **M15.07** Enable limited traffic and gradually expand only while error rate, p95/p99 latency, queue age, tenant boundaries, archive checks and proof integrity meet agreed limits. Check data and control-plane alerts at each increment. Pause immediately on evidence mismatch, unknown authority or leakage.
- **M15.08** On regression, stop the affected path, isolate new side effects and return to the last compatible digest/configuration where safe. Keep accepted rows, outbox, registry and newer immutable evidence. Use a forward repair for incompatible transformations. Never roll back a live database snapshot over later accepted events without an explicit recovery and gap plan.
- **M15.09** Complete the handoff. Assign customer operator, security, application, storage, identity, signer and incident responsibilities. Schedule backup verification, restore and DR drills, dependency updates, vulnerability review, certificate/key rotation, capacity review, cost review, contract compatibility and deprecation notices.
- **M15.10** Verify the final evidence checklist in section 10. Report exactly what is built, measured and released, what remains conditional and the next maintenance date. Publish or tag only as authorized. Keep historical verification tools and a documented secure decommission path.

**Gate** — V63–V65, all selected tests green, residual limitations visible and acceptance recorded. **Recovery** — Reopen the failed task, issue a new candidate for any changed artifact and repeat affected qualification. Do not promote on the strength of an earlier build.

<a id="commands"></a>

## 6. Local build, check and recovery commands

These are **contracts for the agent to implement**. Only the M00 inventory is expected before scaffolding. Commands below use PowerShell from the project root. Match an existing project convention by documenting its equivalent and testing it. Do not assume any command has already run.

### 6.1 Compose services

| Service | Runtime and addressing | Available from |
|---|---|---|
| `mysql` | MySQL 8 family, internal `mysql:3306`, `mysql-data` | M02 |
| `floci` | AWS-compatible local endpoint `http://floci:4566`, `floci-data`, S3 path style | M02 |
| `anvil` | Foundry node `http://anvil:8545`, chain 31337, `anvil-data` | M02 |
| `init` | One-off migration and idempotent local bootstrap, explicit fixture option | M02–M08 |
| `api` | Gunicorn Flask and Jinja via `127.0.0.1:8080` to `api:8000` | M02 |
| `relay` | Poll and publish due outbox rows from the app image | M05 |
| `worker` | Stage worker pool with independent concurrency and deadlines by stage | M05–M09 |
| `reconciler` | Same image, independent scheduled scan loop and deployment authority checks | M05 |
| `tests`, `awscli`, `foundry` | One-shot tools with explicit test profiles, package lock and appropriate entry points | M02, extended by M08 |
| `otel`, `prometheus`, `grafana`, `jaeger` | Internal collector 4317/4318 and Prometheus 9090. Loopback Grafana 3000 and Jaeger 16686. | M11, `obs` |
| `restore`, `backup` | Restricted one-off commands for the recovery bundle and isolated target | M11 |

Inside containers use service names. Never bind MySQL, emulator, signer or RPC to a public interface. For the pinned Floci build, verify `FLOCI_HOSTNAME=floci`, `FLOCI_STORAGE_MODE=persistent` and `FLOCI_STORAGE_PERSISTENT_PATH=/data` with its volume. Run Anvil on its private container interface with `--chain-id 31337 --state /data/chain.json` and no public fork. A graceful state dump may not preserve every historical RPC observation or survive a hard kill. Verify chain identity, historical block and receipt queries after restart. If the pinned node requires additional history configuration, supply it or explicitly report the historical check as indeterminate. Do not silently recreate the chain.

For restore and CI, use unique Compose project names, project-scoped volume/network names, isolated secret files and unique or disabled host bindings. Do not hard-code `container_name` or shared external volumes. No mount of the host Docker socket by the application or emulator. Separate local fixtures, CI and operator-owned data. Only test runners may access the isolated fault controls.

### 6.2 Start and check locally

M00 diagnostic commands are read-only.

```powershell
Get-Location
Get-ChildItem -Force
git rev-parse --show-toplevel
git status --short --branch
git diff --stat
git diff --cached --stat
git --version
wsl --status
docker version
docker compose version
```

M02 onward. `configure-local.ps1` must generate missing disposable settings with restricted access, refuse live endpoints and preserve existing secrets. The `init` service must be usable before optional profiles exist.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
./scripts/configure-local.ps1
docker compose config --quiet
docker compose config --services
docker compose up -d --wait mysql floci anvil
docker compose run --build --rm init
docker compose up -d --build --wait api
docker compose ps
curl.exe --fail --silent --show-error http://127.0.0.1:8080/health/ready
./scripts/check.ps1 -Milestone M02
```

M03 onward. Enable synthetic fixtures only for the local demo, and never print raw credentials in build logs. Introduce each command at its owning milestone. Configure `api` to accept the `audit` console script via `exec` and to authenticate `--interactive` commands through a protected operator prompt.

```powershell
docker compose run --rm init --seed-demo
docker compose exec api audit tenant list --interactive
./scripts/check.ps1 -Milestone M03
```

M05 onward. From M08, rerun idempotent init after adding the local registry and before enabling the anchor stage. The full development stack after M10 starts with these commands following infrastructure startup.

```powershell
docker compose run --build --rm init
docker compose up -d --build --wait api relay worker reconciler
docker compose ps
docker compose logs --tail 80 relay worker reconciler
docker compose run --rm awscli --endpoint-url http://floci:4566 sqs list-queues
docker compose run --rm awscli --endpoint-url http://floci:4566 s3api list-buckets
docker compose run --rm --entrypoint cast foundry chain-id --rpc-url http://anvil:8545
```

M11 observation and non-destructive stop. Run the stop command only after finishing dependent checks. Ordinary restarts must preserve named volumes and the deployment identity.

```powershell
docker compose --profile obs up -d --wait otel prometheus grafana jaeger
./scripts/check.ps1 -Milestone M11
docker compose --profile obs down
```


### 6.3 Test runner contract

Create the runner in M02. At the start of each later milestone register its required suites and test cases with the runner. Keep `tests/coverage-map.yaml` aligned with section 7. Register V01 static checks, V11 and V26 spec checks as early as possible and distinguish them from runtime evidence. M00–M01 work can be checked manually before the runner exists.

- `./scripts/check.ps1 -Milestone M04` runs all applicable gates through M04. `-Suite fast` runs static and unit checks only. Add `integration`, `contracts`, `browser`, `recovery`, `load`, `upgrade`, `offline-infra` and `gate`. Default to `gate`. A narrow run can never mark a whole milestone verified.
- Require an explicit environment profile for external testing. The default is isolated local-only. For example `-Milestone M14 -Track Local` exercises the isolated rehearsal, skips no local requirement and reports AWS items as unverified. `-Track Staging` requires an authorized environment manifest and separate live actions. Never deploy or delete infrastructure from a check command.
- Create a unique lowercase run ID and disposable Compose project. Clear inherited environment/project overrides, validate the effective target without exposing secrets, and use a unique env file and no shared data. Refuse any production endpoint or non-test volume in fault tests. Tokenize PowerShell arguments safely. Check each external command's exit code, fail on timeout, capture diagnostics, and retain failed runs securely.
- Run checks in order. Validate contracts and frozen dependencies, build, format-check, lint, type-check, run unit/import tests, start dependencies, migrate twice, seed isolated data, exercise integration and provider contracts, then API/browser/recovery tests as applicable. Use a separate project for tests that deliberately break a service. Require a known clean state across runs.
- Store test IDs, suite, application revision, environment, fixtures, random seeds, timestamps, exit codes, slowest cases, retry counts, skips and evidence links. Fail on zero tests, missing expected IDs, unexpected skips, weakened assertions or silent fallbacks. Aggregate coverage by module and branch. Require explicit tests for every critical invariant regardless of percentages.
- Provide a documented cleanup command that validates ownership labels and the run ID before removing anything. Never purge developer data, default volumes, unrelated projects or the only copy of failure evidence. Plain `docker compose down` is sufficient for an ordinary stop.

Examples of container checks inside the **isolated test project**. The launcher sets its project, environment and resource isolation first. Give `tests` a command-compatible entry point, configure `awscli` with the AWS CLI executable and mount the Forge project at `/workspace/contracts` in the tools container. Add each test path only when it exists.

```powershell
docker compose run --rm tests ruff format --check .
docker compose run --rm tests ruff check .
docker compose run --rm tests mypy src
docker compose run --rm tests pytest -q tests/unit tests/architecture
docker compose run --rm tests pytest -q tests/integration tests/contract tests/concurrency
docker compose run --rm tests pytest -q tests/e2e tests/security tests/recovery tests/upgrade
docker compose run --rm --entrypoint forge foundry test --root /workspace/contracts
```

**Avoid circular gates.** At each milestone exercise all its newly introduced behavior. When a test family also covers a future feature, record separate cases with the owning milestone. A passing earlier case cannot close the later one. Keep an explicit expected-case manifest keyed by milestone, environment and active feature flags so the runner can detect missing cases.

| Case group | Initial check | Mandatory follow-through |
|---|---|---|
| V02–V06 | M02 containers, capability probes and baseline schema | M03 seeded users, M05 queues, M07 objects and M08 registry persistence. Repeat after any service change. |
| V07–V10 | M03 identity, admin and CLI | M04 active producer checks, M05 replay, M07 archive, M10 browser and export, M12 external identity if selected |
| V11–V17 | M01 examples, M04 live requests and transaction failures | M06–M10 completed proofs, export authorization, regression after version upgrades |
| V18–V23 | M05 controlled test handlers | M06–M09 real workers, then M13 AWS delivery when selected |
| V24–V31 | M06 local commitments, M07 object round trip and independent job dispatch | M08–M09 exercise live local provider alongside S3 failure. M11 repeat after restore. |
| V46–V54 | M02 early scans, M11 complete local qualification through V52 | M12 V53 installer and V54 offline infrastructure. Repeat real provider cases in staging. |
| V59–V65 | M14 local exercises and M15 handoff | Re-run for actual deployed scope. Track AWS and production evidence separately. |

For instance, after M04 the bare minimum reproducible check is `./scripts/demo.ps1 -Through M04` followed by `./scripts/check.ps1 -Milestone M04`. For M11 use `./scripts/demo.ps1 -Through M11` followed by `./scripts/check.ps1 -Milestone M11`. The demo runs against its own synthetic installation. Neither command authorizes a change to a real customer environment.

**Continuous integration schedule**

| Trigger | Minimum work |
|---|---|
| Every change | Schema and compatibility checks, lock consistency, lint, typing, architecture, unit, changed behavior tests, actual MySQL migration and scoped API smoke |
| Merge candidate | Full short integration and contract suite, concurrency, Forge, browser journeys, selected profiles, image scan, secret audit, package build |
| Nightly and before release | Fault suite, randomized scheduling and replay, warm/cold load, soak, restore, upgrades, dependency and infrastructure scans |
| Approved staging window | Real provider parity, key and identity tests, AZ failure, alarms, backup, full regional drill when selected |
| Release candidate | Fresh install, all selected gates, evidence index, immutable artifacts, rollout and rollback rehearsal |

### 6.4 First runnable example and complete demo

Implement `scripts/demo.ps1` incrementally. In M04 allow `-Through M04`. In M11 provide `-Through M11`. Read synthetic credentials from a protected fixture store, issue HTTP calls and assert the following. Do not log raw credentials or payloads.

1. Start clean with tenant A payroll, tenant A HR and tenant B payroll. Verify health and role separation. Submit the event in 4.2 as A payroll. Save the returned reference, receipt and status URL.
2. Resend identical content with reordered fields and an equivalent UTC offset. Require the same receipt. Change `payload.enabled` to false with the same identity and require 409. Repeat the original ID with a separately authorized app and tenant. Require distinct receipts.
3. Use the **A auditor** to read A's event. Try with B's auditor and A's producer. Assert scope denial. Verify one business event for the original key, one receipt, no extra link or duplicate artifact. M04 may stop here with pending statuses.
4. Run the real workers. Wait with a bounded deadline for an event archive, an idle batch seal and a manifest archive. Mine the required extra development block. Compare the database root, archived manifest, local proof calculation and contract getter. Verify the receipt block and policy.
5. Export A's filtered data. Assert isolation, safe spreadsheet fields and audited export. Verify an authorized role change and a denied admin action. Suspend and resume a demo tenant and prove revocations persist.
6. In a separate disposable test project stop only Anvil, submit a new valid event, wait for payload and manifest archive success and confirm proof remains pending or unknown. Restart the same chain and reconcile. If identity or history changed, require a hold. Verify no duplicate logical anchor.
7. Kill a leased worker, delay queue delivery and force an exhausted test job. Inspect the failure, repair it, replay under the recovery role and prove the same job identity. Show the correlated telemetry without exposing content.
8. Save the expected receipt ledger and run the isolated restoration below. Produce one sanitized demo report covering inputs by fixture ID, assertions, elapsed times and residual limitations.

### 6.5 Backup and isolated restoration runbook

Implement `scripts/backup.ps1`, `scripts/restore-drill.ps1` and `scripts/reconcile.ps1` in M11. Support a dry run, target confirmation and an immutable manifest. Command names below describe future interfaces.

```powershell
./scripts/backup.ps1 -Profile Local -OutputDirectory $ProtectedBackupPath
./scripts/restore-drill.ps1 -Bundle $BundlePath -TargetProject $FreshProject
./scripts/reconcile.ps1 -Project $FreshProject -Mode Report
```

1. Supply protected absolute paths and a fresh unique project. Refuse missing, ambiguous or source-equal targets. Record trusted accepted receipt counts and commitments independently of the backup.
2. Quiesce demo writes, signing and dispatch. Drain in-flight commits or explicitly record unsettled intents. Capture one consistent SQL cut using an appropriate transactional backup and schema snapshot. Freeze DDL for the cut. Export exact object versions, inventory, manifest checksums, configuration references and the local chain state plus deployment and receipt history. Never copy live MySQL data files casually.
3. Protect the bundle with integrity checks and encryption, verify it before use and separate keys from contents. Preserve source restoration instructions. Resume the source only after completing the intended cut. Keep a tested older recovery point.
4. Restore without connecting the target to source endpoints. Begin with outbound effects disabled. Validate schema, users, current revocations, policies, key access, receipts, content digests, partition continuity, manifests, object versions, registry and independently checked historical observations.
5. Recreate queues and nonterminal references. Exclude completed, held and parked jobs. Reconcile ambiguous writes and pending anchor attempts in read-only mode first. Test duplicate producer retries. Enable only the isolated target's allowed effects after checks pass.
6. Compare expected, recovered, replayed, missing, conflicting, quarantined and duplicate counts by tenant and range. Exercise a deliberately damaged bundle and one missing decryption key. Require a safe refusal. Record actual recovery duration and point. Retain source and target evidence under policy.


<a id="tests"></a>

## 7. Acceptance test catalog

Use these stable case IDs in the test map and report. Each row is a test family. Split the listed scenarios into independent test cases. Use real MySQL for concurrency and durability. A mock is appropriate for an isolated pure failure branch, with a corresponding live adapter contract test for every supported target. A test that only checks an HTTP status is insufficient when a persisted or external side effect is involved.

### Foundation, access and API

| ID | Test setup and stimulus | Required evidence |
|---|---|---|
| V01 | Compare current checkout, prior progress, PRD, decisions, fixtures, route and permission tables | Intentional changes preserved. Every requirement, example and planned release decision has an owner or test. |
| V02 | Fresh clone with no private local files. Build twice from lock. Start, initialize twice, stop and restart. | Same schema and resource identities. No duplicated fixtures, lost data or hidden host dependency. |
| V03 | Stop RPC, queue or telemetry individually. Then remove the writable DB or required auth configuration. | Ingest stays available for optional failures. Mandatory failure prevents false 202. Liveness and worker readiness explain the difference. |
| V04 | Probe queue visibility, redrive, unordered deliveries, S3 versions and two simultaneous conditional puts. | Verified operations with pinned versions. At most one accepted create for the same key. Unsupported capabilities visible. |
| V05 | Round-trip config, secrets and data keys. Route an event, alert and scheduled trigger. Restart emulator and node. | Returned URLs use internal DNS. Data, supported integrations and, from M08, the registry survive as documented. Missing features have a real fallback test or remain unverified. |
| V06 | Fresh migration, repeat, previous populated revision, incompatible app, concurrent init and forced interrupted migration | One migration owner. Correct revision and privileges. App blocks incompatible schema. Repair or resume retains data. |
| V07 | Bootstrap twice, onboard A and B with same app names, attempt ingestion before activation and create a duplicate grant | One initial admin, correct lifecycle and unique grants. No premature access. |
| V08 | For each matrix cell try the right scope, missing context, wrong tenant, wrong app, wrong role and changed URL or body | Every undesired combination denied in API, CLI, UI, worker and repository. No cross-tenant artifacts, counts or field leaks. |
| V09 | Rotate, expire and revoke credentials. Suspend in a race with ingestion and resume with stale sessions. | Clear transaction ordering, revoked users blocked, valid historical jobs preserved. Cache cannot revive access. |
| V10 | Change role, attempt self-escalation, fail an audit insert, deny replay and interrupt bootstrap | No successful mutation without a durable control event. Denials visible without leaking secrets. No recursive audit loop. |
| V11 | Omit each field, use duplicate keys, excessive depth/bytes, invalid UTF-8, unsupported version, invalid number, timestamp or media type | Stable safe errors. No business records. Boundary values and the valid fixture succeed. |
| V12 | Reorder keys, normalize equivalent timestamps, test Unicode and change actor, time or action | Matching canonical inputs give identical bytes and digest. A material field change conflicts for the same key. Verify the 257-byte fixture. |
| V13 | Trace the commit boundary, block commit, then allow success and repeat after completion | No success before commit. One stored body, one reference, two original intents. Repeat returns original receipt and separate current status. |
| V14 | Concurrent same key with conflicting contents. Retry with the loser. | Only one accepted representation. Losing content consistently returns 409. Winner stays unchanged. |
| V15 | Reuse one producer ID across apps and tenants, query by opaque ref from other scopes and with a producer key | Independent receipts. No global event-ID lookup or unauthorized existence signal. |
| V16 | Race at least 20 identical submissions and concurrent unique submissions for the same partition on real DB connections | One event per key, matching duplicate receipts, no rolled-back sequence gaps or duplicate processing intents. |
| V17 | Fail after each insert, lose response after commit, drop connection during commit and retry original request | Either no business rows or one complete durable unit. An unresolved outcome never produces a speculative receipt. |

### Asynchronous processing, proof and archive

| ID | Test setup and stimulus | Required evidence |
|---|---|---|
| V18 | Stop queue, accept, restart. Kill relay after send and before local acknowledgement. Return partial publish failures. | Pending intentions survive. Only failed entries retry as needed. Duplicate deliveries create one logical completion. |
| V19 | Kill worker before and after external effect, then after DB completion but before delete. Expire a lease and deliver a stale result. | Correct owner resumes. Stale result cannot overwrite newer state. Delete follows durable completion or successor. |
| V20 | Drop a sent message, expire visibility, remove test queue, restart reconciler concurrently and disable scheduler | Database scan reconstructs all due work with bounded duplication. No terminal, parked or held job silently reopened. |
| V21 | Deliver malformed, cross-stage, stale generation and foreign-scope pointers. Exhaust one retry budget. | Invalid inputs cannot redirect work or disclose content. Durable failure, DLQ, safe diagnostics and alert are correlated. |
| V22 | Attempt unauthorized, reasonless, cross-tenant, stale and two concurrent valid replays | One authorized replay generation with actor and reason. Previous history retained. No duplicate logical effect. |
| V23 | Fail event routing, reject a single event entry, interrupt SNS subscriber and duplicate an alert | No false notification completion or lost audit intent. Deduplicated alert eventually reaches the local sink or is visibly parked. |
| V24 | Deliver sequences 3, 1, 2, 2, run competing workers, withhold a predecessor and process another tenant | Exactly one link per event, monotonic order, a visible gap only for the affected partition and continued payload archiving. |
| V25 | Test count boundary minus one, exact count, count plus one, deadline-only closure, racing scanner and restart during seal | No empty or overlapping batches. Exactly one sealed immutable range and pair of next-stage intents. No last-event starvation. |
| V26 | Independent calculation for 1, 2, 3, 5, 8 and multiple batches. Change byte, scope, sequence, proof side or preceding link. | Reference values match. Bad proofs fail. Full range checks detect missing and reordered links when compared to trusted evidence. |
| V27 | Request scoped event proof before and after seal. Deny another tenant. Verify offline with and without trusted predecessor or payload. | Honest distinction among membership, continuity, local validity, unavailable bytes and independently anchored verification. |
| V28 | Archive before seal with disabled RPC. Separately deny S3 and keep RPC healthy. Restore both in reverse order. | Acceptance unchanged. Event and manifest receipts independent. Valid ready anchors can progress during S3 outage from DB evidence. |
| V29 | Lose response to object PUT, retry concurrently, inject conflicting existing bytes, missing prior version and a delete marker | One logical receipt. Compare exact version and digest. No blind overwrite, unexpected recreation or silent mismatch. |
| V30 | Rotate data key and configuration, remove decryption permission, tamper with a disposable archived copy and try a foreign prefix | Historical reads follow frozen identity. Unauthorized or corrupt bytes never returned as valid. App does not expose bucket access. |
| V31 | Hold before expiry, change policy after acceptance, race hold with deletion, retire tenant, simulate partial expiration and restore | Default dry run. Holds honored. Expiration audit survives. Original and conflicting retries respect the tombstone. No regeneration of erased payload or fabricated verification result. |
| V32 | Forge unit, fuzz and invariant tests for registry authority, duplicate, conflict, emitted event and privilege change | One root per key. Conflict rejected. Correct authorization. No tenant data in call or event. |
| V33 | Compete for nonce, crash after reservation and after signed write, fail DB save, restart with an outstanding signed attempt | Unique reservation and valid durable pre-broadcast intent. No send before save. Secrets and raw bytes absent from telemetry. |
| V34 | Observe missing, unsuccessful, successful but insufficiently confirmed, wrong-contract and canonical successful receipts | Confirmation requires correct network, registry, event, mapping, canonicality and configured policy. Compare independent Cast output. |
| V35 | Drop RPC response after submission, stop mining, restart a worker and lose receipt persistence | Reconcile original hash first. Unknown stays visible. No unrelated nonce, new root or duplicate logical anchor. |
| V36 | Simulate conflicting nonce, unauthorized signer, justified same-nonce replacement and two inconsistent providers | Preserve every attempt, enforce fee and authority policy and hold unresolved disagreements. |
| V37 | Revert a development snapshot, change a canonical block, reset a node using the same chain ID and change registry code | Reopen superseded proof and halt unsafe submissions. Chain ID alone never qualifies the replacement. |
| V38 | Prolong RPC outage and then simultaneous S3 outage, inject queue backlog and restore services in varied order | Independent archive capacity, bounded resource use, no orphaned receipts and eventual recovery or explicit hold. |
| V39 | Request current evidence with stale provider observations, reorg, valid root but unavailable receipt and expired content | API, UI and CLI distinguish stale, unknown, mismatch and expired. Preserve historical verification time and reason. |


### User journeys, operations and release

| ID | Test setup and stimulus | Required evidence |
|---|---|---|
| V40 | Search combined filters with tied times, insert between pages, alter cursor, change roles and compare `EXPLAIN` plans | Stable documented ordering, bounded queries, no repeated rows in a stable dataset and no cursor carrying access across scopes. |
| V41 | Compare CSV to scoped snapshot, test limit minus one, exact limit and excess for rows and encoded bytes | Correct filtered rows and columns. Reject excess before stream. No implicit truncation, raw payload leak or cross-tenant data. |
| V42 | Export fields with spreadsheet prefixes, leading whitespace, control characters, multilingual data, embedded separators and newlines | Valid round-trip of documented safe representation. Spreadsheet checks demonstrate formula mitigation for supported clients. |
| V43 | Interrupt CSV, revoke immediately before release, fail audit start and crash after audit start | No unaudited release. Started, denied, interrupted and completed outcomes are discoverable and accurately described. |
| V44 | Run browser and CLI journeys for each actor, use keyboard navigation, inject untrusted display strings and switch tenants | Escaped rendering, focus and errors usable, correct scope, secure no-store behavior and separate statuses. |
| V45 | Expire sessions, submit missing CSRF, rotate auth keys, test issuer, client, token type, subject and clock errors when OIDC selected | Invalid identity rejected. Session renewal and logout work. No bypass under stale identity or missing provider configuration. |
| V46 | Exercise request limits, authorization failures, restricted network access, production settings guards and privileged file permissions | Deny-by-default behavior and safe error codes. No live calls in local mode, secret exposure, unexpected public listener or unsafe debug route. |
| V47 | Trace one event across processes. Insert secret-shaped canaries, stop telemetry collector, trigger and resolve a stalled job. | Correlated, bounded telemetry and actionable alert. No canary value in logs, traces, metrics, exception reports or CI output. |
| V48 | Run the workload protocol below with one noisy tenant, failing destination, backlog and recovery | Reproducible throughput and latency report, fairness and resource limits, complete receipt reconciliation and explicit target comparison. |
| V49 | Validate dependency lock, licenses, import graph, lint, type checks, known-vulnerability, secret, image and IaC scans | Stable builds, scoped findings and retest evidence. No unresolved critical exposure or silent scanner failure. |
| V50 | Terminate processes during each nonterminal state, interrupt DB, exhaust a bounded pool and simulate low disk space safely | No false acceptance. Existing committed work resumes. Backpressure protects remaining data and alerts operators. |
| V51 | Restore a fresh target, retry original producers, compare scoped histories, corrupt a copy and withhold a required key | Successful consistent cut is verified. Corrupt or inaccessible restore cannot go live. Holds and revocations remain enforced. |
| V52 | Upgrade an old schema, old messages and old proof fixture. Interrupt the backfill, run mixed versions and roll back compatible code. | Backfill resumes without duplicate effects. Old receipts, canonical bytes, proof and permission rules remain valid. |
| V53 | Install only from a release bundle, run preflight, bootstrap twice, rotate keys and run the demo | Repeatable independent installation with no developer secrets or host-only paths. Exact feature support is documented. |
| V54 | Validate IaC, rendered chart, security policies and environment schema offline. Inspect live planned/applied AWS settings separately. | Offline reports and live evidence distinct. Private networking, encryption, expected roles, backup and no unreviewed resource replacement. |
| V55 | Use real private DNS and TLS, identity, least-privilege roles, SQS/S3, restricted access, event routing and operators in staging | Actual provider APIs and denied cases pass. No admin payload access by default. Alarms and configuration restoration work. |
| V56 | Exercise authorized signer with development network, disabled key, independent providers, insufficient funds and wrong chain | Correct signer and transaction, enforceable limits, controlled pause, recovery and no duplicate logical submission. |
| V57 | Fail over the database, terminate pods, interrupt a zone, rotate credentials and saturate worker replicas | Single regional writer maintained. No unintended regional promotion. Correct idempotency and recovery within measured limits. |
| V58 | Restore an older verified backup and archive using regional decryption keys. Include a later revocation. | Correct recovery cut, destination checks and entitlement reconciliation. Evidence gaps measured and isolated. |
| V59 | Deny authority renewal, partition the control path and attempt concurrent primary and standby writes and broadcasts | At most one active holder. Direct old endpoints and stale sessions cannot mutate. Unproven fencing halts promotion. |
| V60 | Promote with replica lag, stale DNS, missing messages, an unavailable signer and degraded login flow | Gated API recovery only after data and entitlement checks. Rebuilt queues, permitted identity behavior and independently paused signing. |
| V61 | Rebuild the former site, reverse replication, cut back once and repeat the outage | No stale writer rejoins. Independent authorization and data checks repeated. Measured recovery record retained. |
| V62 | Create a missing acknowledged event and an external root ahead of the database. Replay retained and missing producer data. | Recovered, missing and divergent outcomes counted separately. No sequence reuse, fabricated history or zero-loss claim. |
| V63 | Independent operator follows customer guide, runs the two-tenant demo and checks historical proof without author assistance | Reproducible documented results and signed-off acceptance matrix for the chosen scope. |
| V64 | Trigger a rollback condition during canary, preserve already accepted events and revalidate the prior compatible release | Rollout pauses safely. One writer. Backlog, receipts and proof reconcile. Local rehearsal and real promotion recorded separately. |
| V65 | Review handoff, incident contact, license decision, upgrade window, offboarding, restore calendar and evidence archive | All required owners and decisions recorded for actual distribution and operation. Unselected capabilities are labeled. |

### Workload protocol for V48

These settings describe a repeatable starting experiment. Do not infer a contractual capacity from them.

1. Record revision, machine, CPU, RAM, storage, Docker limits, test versions, DB settings, workers, dataset size and load-generator location. Baseline with one synthetic tenant and a preloaded set, then at least three tenants including a deliberately busy one. Use distinct app credentials. Include small, medium and near-limit test payloads.
2. Establish correctness under a single client. Run a two-minute warm-up and a five-minute baseline. Increase offered load in measured steps until latency or queue age grows without recovery or a safety limit is reached. Stop before disk exhaustion. Record offered and completed throughput independently.
3. Repeat the chosen sustainable load with a documented mix such as 70% new submissions, 10% retries, 15% reads and 5% evidence checks. Run bounded CSV exports concurrently. Include a short burst, a 30-minute local soak and an approved longer staging soak. Repeat stable trials to expose variance.
4. Interrupt a destination for a fixed interval and measure backlog growth, maximum age, time to drain, tenant fairness and CPU, RAM, disk, connections, lock wait, deadlocks and external error rates. Report p50, p95 and p99 separately for HTTP acceptance, search, export, commit-to-archive, commit-to-seal and commit-to-verification.
5. Match submitted unique accepted keys to stored receipts, archive versions, membership and registry commitments after drain. Explain every rejection, duplicate, unresolved effect and hold. Record any data mismatch as a correctness defect even if latency is excellent. Propose deployment-specific budgets with owners after measurement.


## 8. Optional profiles and alternatives

Implement only selected profiles. Give each a configuration flag, readiness behavior, failure policy, documented cost, independent CI job and a removal path. Failing an optional dependency must not corrupt a required data path. If a chosen profile provides mandatory authentication or protection, fail closed when that control is unavailable.

| Profile | Add after | Implementation steps and proof |
|---|---|---|
| Alternate local AWS emulator | M02 | Replace the endpoint and init adapter deliberately, verify usage terms, run V04–V05 and V18–V31. Avoid two competing providers on the same network/port. |
| Nginx and local TLS | M02 | Add local CA, trusted proxy list, TLS termination, request limits and timeouts. Test spoofed forwarded headers, certificate expiry and secure cookies. Do not install trust roots silently. |
| Keycloak or another OIDC IdP | M03 | Use authorization code flow with PKCE, state and nonce, issuer and key rotation checks, subject mapping, bounded sessions and logout. Test revoked membership, stale keys and lost IdP. |
| Redis for cache or limits | M04 | Prefix by environment, tenant, app, principal and policy version. Invalidate on membership change. Exercise stale cache, failover and fallback. SQL remains authoritative for deduplication and access. |
| Kafka or Redpanda producer | M05 | Authenticate the source and bind topic or principal to permitted scope. Normalize to the same envelope. Commit offsets only after durable receipt or durable rejection handling. Test rebalance, duplicates, malformed message and conflicting retry. |
| Policy enrichment | M06 | Add versioned classification, risk and compliance labels using approved rule definitions. Keep enrichment separate from producer bytes. Test historical policy retrieval, missing rule, override audit and replay stability. |
| Large asynchronous export | M10 | If approved limits require it, create a durable scoped snapshot job with bounded lifetime, encrypted output, live authorization on download, cancellation, cleanup and audited expiry. Test revoked users, duplicate request, timeout and partial file. |
| WebSocket status updates | M10 | Use only if bounded polling is inadequate. Authenticate subscription and each delivered subject, recheck grant changes, resume from last durable status and test disconnects and cross-tenant subscriptions. |
| Loki, Alloy, Mailpit or OpenSearch | M11 | Route redacted logs or synthetic mail to an isolated sink, verify restricted search, retention and absence of real external delivery. Limit indexing volume. |
| Local Kubernetes rehearsal | M12 | Load the same image into kind or an equivalent local cluster, render Helm, migrate, roll, reschedule and check rollback. This verifies packaging only. |
| Different chain or archive backend | M12 | Implement the existing internal ports, capabilities and migration process. Preserve old evidence readers. Repeat relevant contract, outage and restore tests before claiming support. |

<a id="coverage"></a>

## 9. Product acceptance and requirement traceability

This table embeds the baseline so a coding agent does not need access to the original chat. Keep the primary product text in `REQUIREMENTS.md`. The M01 test map expands each row to actual suite names. All P0 and P1 rows below belong to this implementation. P1 identifies ordering priority.

| PRD | Priority | Deliverable | Build | Minimum test families |
|---|---|---|---|---|
| FR-01 | P0 | Versioned envelope with event time, actor, action, resource, payload and scope | M01, M04 | V11, V12 |
| FR-02 | P0 | Credential-derived tenant and app, denied mismatch | M03, M04 | V07–V09, V15 |
| FR-03 | P0 | Committed receipt and durable future work before success | M04, M05 | V13, V16–V18 |
| FR-04 | P0 | Same content returns receipt, changed content conflicts | M04 | V12–V17 |
| FR-05 | P0 | Scope isolation across every entry point, projection and recovery action | M03–M11 | V08, V09, V15, V21, V22, V27, V30, V40–V45 |
| FR-06 | P0 | Bounded filtered search and pagination | M04, M10 | V15, V40 |
| FR-07 | P0 | Audited, bounded CSV within field and tenant scope | M10 | V41–V44 |
| FR-08 | P0 | Independent archive and integrity status with evidence quality | M04, M06–M10 | V25–V28, V32–V39, V44 |
| FR-09 | P0 | Archive can continue despite proof failure | M05–M09 | V24, V28–V30, V38 |
| FR-10 | P0 | Durable recovery, bounded retries and uncertain outcome handling | M05, M09 | V18–V23, V29, V33–V39, V50 |
| FR-11 | P1 | Tenant-defined access and retention, holds and safe expiration | M03, M07, M10 | V09, V30, V31, V51 |
| FR-12 | P1 | Audited tenant, application and credential lifecycle | M03, M04, M10 | V07–V10, V44, V45 |
| FR-13 | P1 | Visible failed work, authorized repair and replay | M05, M09, M10 | V19–V23, V35–V39, V44 |
| FR-14 | P1 | Configurable, qualified adapters and self-hosted setup | M02, M07, M08, M11–M15 | V01–V06, V30, V46–V65 as selected |

### Final release evidence index

Require a separate outcome for each claim. One green unit suite cannot stand in for the deployment environment.

| Claim | Mandatory evidence | Owner responsible |
|---|---|---|
| Durable acceptance and idempotency | Transaction fault results, unique receipt reconciliation, producer replay example | Application owner |
| Tenant isolation and data privacy | Full permission matrix, admin audit sample, revocation and redaction evidence | Security and tenant owners |
| Usable search and export | Browser, API and CSV examples, field policy, limits and audit start/outcome | Product owner |
| Tamper-evident integrity | Independent vector check, sealed manifest, receipt, canonical block, proof interpretation and negative cases | Evidence and signer owners |
| Recoverable archive and async delivery | Conditional storage test, replay evidence, queue reconstruction, outage and restart results | Operations owner |
| Capacity and availability | Repeated workload measurements, thresholds, capacity constraints and alert routing | Platform owner |
| Installable, maintainable release | Checksummed package, clean install, migration, rollback, license and operations guide | Release owner |
| Recovery for the selected environment | Clean restore with counts and gap report. For AWS DR, independent fencing, promotion, failback and measured objectives. | Incident lead |

<a id="finish"></a>

## 10. Final decision and session handoff

Close a milestone only when all of its selected tasks and required tests have evidence, prior scope still passes and documentation matches the code. Record failures honestly. A local build may be labeled **local evaluation verified** after its selected gates. Use **staging qualified** only after the corresponding live environment checks. Use **production released** only for an authorized rollout with a successful post-deployment review.

### Stop conditions for release

- Evidence of an acknowledged event missing without an approved, reconciled recovery disposition, a duplicate logical proof, wrong root, uncontrolled nonce or an unsupported verification claim.
- Tenant leakage, unsafe privileged action, unauthorized replay, bypassed hold, exposed secret, untrusted access context or unresolved critical security defect.
- Inability to restore the selected deployment, inconsistent backup, missing key material, stale authorization or unproven exclusive writer/signer control.
- Missing required test results, blocked migration recovery, unexplained regression, failed release controls, missing distribution rights or unmet approved targets.

## 11. Design inputs and implementation references

### Project inputs reconciled here

- User-provided **Audit Logging & Integrity Framework** review draft v0.1, dated 20 December 2026. FR-01 through FR-14, including conditional technology choices and undecided service targets.
- **Audit Platform Master Plan** and **Complete Local Runbook**. The milestone numbers, existing work, Windows workflow and local-first scope are preserved.
- The six supplied diagrams covering the full local blueprint, regional recovery, local technology choices, hexagonal ports, Docker Compose and the original end-to-end architecture. The resolutions in section 3 take precedence over contradictory example flows for this proposed implementation.

### Primary technical references

Verify features against pinned releases, accounts and Regions when implementing. Links define external behavior. The workflow choices, workload numbers and release gates in this plan are project proposals.
 
| Topic | References |
|---|---|
| Local services and test isolation | [Compose networking](https://docs.docker.com/compose/how-tos/networking/), [startup ordering](https://docs.docker.com/compose/how-tos/startup-order/), [project names](https://docs.docker.com/compose/how-tos/project-name/), [one-off commands](https://docs.docker.com/reference/cli/docker/compose/run/) |
| Local cloud API tests | [Floci environment settings](https://floci.io/floci/configuration/environment-variables/), [service inventory](https://floci.io/floci/services/), [SQS](https://floci.io/floci/services/sqs/), [S3](https://floci.io/floci/services/s3/) |
| Input and output formats | [RFC 8785 canonical JSON](https://www.rfc-editor.org/rfc/rfc8785), [RFC 9457 HTTP errors](https://www.rfc-editor.org/rfc/rfc9457), [OWASP CSV injection](https://owasp.org/www-community/attacks/CSV_Injection) |
| Durable handoff and queue semantics | [MySQL locking reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html), [transactional outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html), [SQS at-least-once delivery](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html), [visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html), [DLQs](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html), [PutEvents](https://docs.aws.amazon.com/eventbridge/latest/APIReference/API_PutEvents.html) |
| Evidence storage | [S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html), [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html), [replication prerequisites](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-requirements.html), [encrypted replication](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-config-for-kms-objects.html) |
| Chain observation and signer integrations | [Anvil command reference](https://www.getfoundry.sh/reference/anvil/anvil), [transaction receipts](https://ethereum.github.io/execution-apis/api/methods/eth_getTransactionReceipt/), [canonical blocks](https://ethereum.github.io/execution-apis/api/methods/eth_getBlockByNumber/), [KMS key types](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html), [KMS signing API](https://docs.aws.amazon.com/kms/latest/APIReference/API_Sign.html) |
| Deployed identity and recovery | [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html), [Cognito replication limitations](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-multi-region.html), [RDS read replicas](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html), [cross-Region replicas](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.XRgn.html), [point-in-time restore](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html) |
