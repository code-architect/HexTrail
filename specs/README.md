# Version 1 contracts

M01.03 defines proposed interfaces, not a running API. `openapi.yaml` is
OpenAPI 3.1, with JSON Schema 2020-12 files under `schemas/v1/`. The schemas
apply to JSON data after strict decoding. Run `python scripts/check_contracts.py`
from the root with PyYAML, jsonschema and referencing available. M02 must lock
these development dependencies. This check validates schemas, fixture outcomes,
local references, operation IDs and path parameters; it does not exercise HTTP,
authorization, persistence or evidence verification.

## Identity and data exposure

Bearer tokens identify service or human API principals. Every operation checks
current grants and its `x-required-permissions`; these permissions are enforced
by the application, not by an OAuth scope declaration. Tenant scope comes from
the authenticated context. Tenant path parameters and optional envelope tenant
are assertions to validate. A platform administrator has no implicit event,
payload, archive or export access. Tenant lifecycle operations require the
installation role; tenant administrators manage only their own apps and grants.

Default event projections contain event reference and receipt. The optional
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
  ordering. Export uses the same filters but supports at most 5000 rows and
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
- Pending proof retrieval returns 202 with a status document; pending status
  retrieval itself returns 200. Provider observations are outside immutable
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
M01.04 owns the machine-readable role and transition fixtures, M01.05 the
canonical/proof vectors, and M01.08 the full route/example walkthrough gate.
