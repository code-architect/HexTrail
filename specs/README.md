# Version 1 contracts

M01.03 defines proposed interfaces, not a running API. `openapi.yaml` is
OpenAPI 3.1, with JSON Schema 2020-12 files under `schemas/v1/`. The schemas
apply to JSON data after strict decoding. Run `python scripts/check_contracts.py`
from the root with the tools in `review-requirements.txt` available. M02 must lock
these development dependencies. This check validates schemas, fixture outcomes,
local references, operation IDs and path parameters; it does not exercise HTTP,
authorization, persistence or live provider evidence verification. Frozen
canonicalization/proof vectors are now checked independently in Python.

The [M01.06 threat model](../docs/security/threat-model.md) links the specified
controls and trust assumptions to harmful outcomes and planned verification
cases, including the limits of local anchoring and privileged recovery.

The [M01.07 local profile and support matrix](../docs/local-profile.md) records
selected components, deferred optional profiles and qualification status.
`fixtures/v1/local-profile.json` and `fixtures/v1/local-performance.json` are
versioned specifications for the future local runner, not application settings
or measurements. Service targets remain unset pending D07 measurement/approval.

The [M01.08 review](review-m01.md) records corrected interfaces, all five
walkthroughs and the M01 specification gate. The [coverage map](coverage-map.json)
binds real check entry points and keeps unimplemented runtime cases pending.

## Frozen canonicalization and proofs (M01.05)

The normative local profile is in [canonicalization-v1.md](canonicalization-v1.md)
and [proof-v1.md](proof-v1.md). The frozen values are under `fixtures/v1/vectors/`.
Install the additional dependency into your active development environment with
`python -m pip install -r specs/review-requirements.txt`, then run:

```powershell
python scripts/check_contracts.py
node scripts/generate_vectors.mjs --check
```

The Python command compares a separate library-based calculation against frozen
expected bytes/digests/paths. The Node command independently reproduces all
expected files without modifying them. Source-generation runtime is recorded
in the fixtures; a subsequent Node runtime version may differ if values match.
No generator runs implicitly in the checker. Changing these versioned fixtures
requires review of compatibility, not regeneration to make a failing test pass.

## Identity and data exposure

Bearer tokens identify service or human API principals. Every operation checks
current grants and its `x-required-permissions` conjunction or explicit
`x-permission-alternatives` (OR of conjunctions); these expressions are mutually
exclusive. Permissions and `x-required-guards` are enforced
by the application, not by an OAuth scope declaration. Tenant scope comes from
the authenticated context. Tenant path parameters and optional envelope tenant
are assertions to validate. A platform administrator has no implicit event,
payload, archive or export access. Tenant lifecycle operations require the
installation role; tenant administrators manage only their own apps and grants.

Default event projections contain event reference, receipt and safe metadata
(app/event/time/action, optional actor/resource under field policy). The optional
`event` field in `event-view` requires the separate `payload:read` grant.
Credential tokens are returned only once by authorized creation/rotation and
must never appear in list results, logs or audit summaries. Job inspection
contains safe status metadata only. Error detail and field locations must not
echo input values, credentials, object keys, signed bytes or provider internals.
The grant permission strings must be checked against the role allowlist in
M01.04; arbitrary permission names never grant authority.

Browser GETs render escaped HTML; POST login and logout require CSRF validation.
Use Secure/HttpOnly/SameSite session cookies in deployed profiles, rotate the
session on login, and invalidate it on logout/revocation. Login has no prior
authenticated-session requirement; it still requires an anonymous CSRF token.
The browser route permissions match the corresponding REST operations.

## Semantic validation beyond JSON Schema

- Enforce 256 KiB before decoding, maximum nesting depth 16, strict UTF-8 and
  Unicode, no duplicate keys at any depth, no nonfinite values, no floats
  (including a `1.0` token), and safe integer bounds. JSON Schema treats `1.0`
  as an integer; lexical number rejection belongs to the request decoder.
- Normalize timestamps to UTC with six fractional digits before canonicalizing.
  Preserve producer strings and case. Validate prohibited-field policy before
  commit. Do not mutate accepted bytes for display redaction.
- Search defaults to 50 and caps at 200 rows, at most 31 days per query.
  Validate time order and bind the opaque 15-minute cursor to scope, filters and
  ordering. Export has its own schema, reuses filters without a page cursor,
  and supports at most 5000 rows and
  10 MiB, with audited authorization before bytes and formula-safe CSV cells.
- Acceptance and retry return the same stored receipt after commit. Enforce the
  case-sensitive tenant/app/event tuple and compare complete canonical content.
  An uncertain commit returns 503 only after writer lookup cannot resolve it.
- Job messages contain pointers only. Load subject and tenant from the durable
  job; validate stage and current dispatch generation before claiming work.
  Replay uses a required reason and expected row version and preserves logical
  identity. No CRUD route mutates or deletes accepted events.
- Manifest count must equal ordered member count and inclusive sequence range.
  Members must be contiguous and belong to the same tenant/app/partition.
  Proof leaf index must be less than tree size; membership, heads, sibling sides,
  levels, root and digest require independent verification. The zero-filled
  manifest/proof fixtures exercise structure only. M01.05 owns reference vectors.
- Pending proof/archive retrieval returns 202 with only its resource's status
  projection (`proof-status.json` / `archive-status.json`); event-status retrieval
  itself returns 200 under event:read. A narrow resource grant does not release
  another projection. Provider observations are outside immutable
  manifests. A successful schema check never establishes valid evidence.
- Mutating admin endpoints require a reason and an expected version where a
  resource already exists. Allowed lifecycle transitions and legal holds are
  checked by the use case and recorded in the same transaction as control audit.
  No local endpoint performs automatic retention deletion.

## Compatibility

Envelope `schema_version`, job `version`, manifest `version` and proof `version`
are explicit. Receipt and HTTP error v1 shapes are tied to `/v1` and their
versioned schemas. Unknown envelope properties and unsupported versions fail
validation; incompatible fixtures must not be coerced into supported versions.
Never reinterpret historical canonical bytes, manifests, receipts or job intent.
Keep old readers and canonicalization rules for supported retries and evidence.
Breaking required fields, meaning, number rules, normalization or proof behavior
requires a new format version and a recorded migration/compatibility decision.
New responses must be tested against existing strict consumers before adoption.
No schema changes alone authorize migration of persisted events.

## Fixture outcomes

`fixtures/v1/cases.json` records the expected schema and HTTP/parser outcomes.
The cross-tenant fixture is structurally valid and expects a runtime 403 for
tenant-a credentials. The duplicate-key fixture expects parser rejection before
schema validation. M03/M04 must register runtime test names for both cases.
M01.05 owns the canonical/proof vectors, and M01.08 the full route/example
walkthrough gate.

## Role and lifecycle fixtures (M01.04)

- `fixtures/v1/permissions.json` contains the permission catalog and role
  eligibility ceilings. Suggested default permissions still require explicit
  current grants. Tenant administration needs tenant scope; event and job
  operations also need application scope. Installation permissions remain
  separate. Internal service permissions never authorize public API actions.
- `fixtures/v1/transitions.json` contains 15 state machines. Each edge records
  legal predecessors, target, owning role, required permission, named guards,
  SQL commit unit and retry policy. Guard and transaction catalogs supply the
  meanings. Unspecified edges deny; terminal states have no outgoing edges.
- `authorization-cases.json` supplies synthetic trusted context and expected
  permission outcomes. `transition-cases.json` supplies edge/guard examples,
  missing-precondition cases and forbidden shortcuts. The checker interprets
  those declared facts; it does not obtain or verify real identity or leases.

Runtime roles distinguish relay, scheduler, stage worker and policy worker.
Explicit tenant administration during PROVISIONING completes policy/app setup
before platform activation; ordinary ingestion/reads require active tenant/app.
Only platform authority may perform the initial-admin bootstrap command.
A stage worker needs its stage permission and, for generic claim/completion,
`job:execute`, with an independently checked assigned stage matching the durable
job. Recovery permissions are separate from tenant administration. A suspended
tenant permits only explicitly scoped recovery and committed service work;
ordinary user access and ingestion remain blocked. Expired/revoked credentials,
stale authorization versions and revoked memberships deny access. Worker
authorization uses its service identity, not the original producer credential.

`HELD` remembers the preceding local evidence state. Release may restore only
that recorded state after evidence and safety checks, never invent a chain
entry. The `hold` machine describes tenant legal/policy holds; security holds
on processing use the scheduler/evidence machines and recovery permissions.
`EXPIRED` archive data is a deliberate lifecycle outcome with no active legal
hold; policy execution is disabled locally. `UNKNOWN` provider outcome enters
reconciliation, and `REORGED` cannot go directly to signing. Preserve original
receipts, observations, signed intent and historical reports in all cases.

`DONE` jobs cannot replay. `PARKED` ends an execution generation and requires
explicit scoped replay. `SENT` terminates one dispatch attempt, not its job:
the scanner may create a successor PENDING dispatch for an unfinished job
after the grace interval, retaining the old acknowledgement. `CONFIRMED` and
`VERIFIED` are observations that may later become stale; they are not global
terminal states. New verification reports preserve earlier reports.

`python scripts/check_contracts.py` now checks these fixtures as well as the
M01.03 contracts: permission coverage for every API operation, ownership and
guard references, graph reachability, terminal edges, status-schema agreement,
and expected positive/negative outcomes. Runtime security, concurrency, lease
expiry, rollback and side-effect replay tests remain M03–M09 responsibilities.
