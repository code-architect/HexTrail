# Decision log

Recorded design decisions, rationale, and compatibility impact. Per
PLANS.md §3 and §5, capture any material deviation, rationale, compatibility
impact, and revised tests here. Do not silently change previously consumed
formats.

## Delivery track

- **Local development and evaluation is the default.** Complete M00–M11,
  M12 packaging and offline validation, M14 isolated rehearsal, and M15 local
  handoff. Use synthetic data, local services, test keys, and a development
  chain. Label unexecuted cloud work explicitly.
- Cloud/AWS staging (M12–M15 AWS track) is opt-in and requires explicit
  operator authorization. No public network, real chain, production account,
  or free cloud assumption is implicit.

## D01 — Package and module names

**Decision:** Python package `src/audit_platform/` (not `src/audit_system/`),
Flask entry `POST /v1/events` (not `POST /audit-events`), HTTP 202 receipts
(opaque `event_ref`, `receipt_id`) rather than 201 acceptance receipts.

**Why:** PLANS.md §4.1 fixes `src/audit_platform/*` as the canonical paths;
§4.2 fixes `POST /v1/events` and the 202 receipt shape with `event_ref` and
`status_url`. The earlier throwaway `audit_system`/`/audit_events`/201 code
was removed because it diverged from these contracts.

**Compatibility impact:** None yet — this is the first committed code line.
Future formats are versioned and must not silently change meaning.

## D02 — Stack and compatibility

**Decision:** Python 3.12 container, Flask 3, SQLAlchemy 2, PyMySQL, supported
MySQL 8 release, Floci (`floci:4566`) as the default local AWS emulator,
Foundry/Anvil for the local development chain. Pin compatible patches and
digests in M02.

**Why:** PLANS.md D02 and ARCHITECTURE §11 propose this stack; §3 resolves
"LocalStack and Floci both appear" by choosing Floci as the default, probing
each pinned API, and requiring any replacement to pass the same suite.

**Compatibility impact:** Dependency lock and each supported upgrade require a
decision record. Do not assume emulator parity — verify conditional creates,
S3 semantics, restart persistence.

## D03 — Tenant and human identity

**Decision:** Scoped tokens, local user sessions, role matrix, isolated admin.
Authentication resolves `TenantContext` from authenticated subject, active
tenant, permitted apps, role, scope, authorization version, and request ID.

**Why:** PLANS.md D03 and §4.3. Real onboarding, federation, and MFA are
deferred.

**Compatibility impact:** Required before real onboarding, federation, and MFA.

## D04 — Data contract

**Decision:** Sections PLANS.md 4.2–4.6 (event envelope, canonicalization,
hash/proof v1, reference vectors), time limits, CSV policy, and proof vectors.

**Why:** PLANS.md D04. Canonical input uses RFC 8785 on a restricted JSON
profile; SHA-256 Merkle trees with frozen reference vectors.

**Compatibility impact:** Required before first persistent events or format
migration. Version previously consumed formats; never silently change meaning.

**M01.05 freeze (2026-12-21):** `specs/canonicalization-v1.md` and
`specs/proof-v1.md` document this same construction. Frozen bytes and expected
values are under `specs/fixtures/v1/vectors/`. Independent Node and Python
checks agree, including the published section 4.6 vector. This records the
existing D04 format; it introduces no envelope, tenant or proof behavior change.

## D05 — Privacy and retention

**Decision:** Reject prohibited sensitive fields before acceptance; no automated
purge; preserve holds; retention is versioned and tenant-controlled.

**Why:** PLANS.md D05 and ARCHITECTURE §17 / REQUIREMENTS NFR-02.

**Compatibility impact:** Required before real customer data, archival locks,
or destructive retention.

## D06 — Proof target

**Decision:** Development chain only by default (Anvil, chain ID 31337).
Record chain identity, registry, confirmations, signing controls, and provider
trust.

**Why:** PLANS.md D06 and ARCHITECTURE §10.4. Any external chain or
operator-funded transaction requires this decision first.

**Compatibility impact:** A laptop emulator is insufficient for a production
claim.

## D07 — Capacity and failure budgets

**Decision:** Defer measurement. Service objectives require measurement and
stakeholder agreement before publication.

**Why:** PLANS.md D07 / REQUIREMENTS NFR-05.

## D08 — Deployment and DR

**Decision:** Single local installation. Define approved Regions, residency,
backup destinations, independent authority, RPO/RTO, and identity recovery
before live infrastructure or failover.

**Why:** PLANS.md D08.

## D09 — Release ownership

**Decision:** Named release operator, security contact, support window,
escalation, and patch process required before customer release.

**Why:** PLANS.md D09.

## Scope boundaries

Excluded from v1: centralized SaaS tenancy, billing, public raw logs, a
general third-party plugin SDK, legal certification, unconditional chain
finality. Free distribution does not decide source publication or license.

## Milestone gate reference

- M00: verify starting point (inventory, baseline) — in progress
- M01: contracts, decisions, OpenAPI, schemas, role matrix, state transitions,
  canonicalization/proof vectors, threat model, decision log
- M02: runnable local foundation (Compose, migrations, probes, CI, isolated
  tests)
- M03–M04: first usable ingestion/search slice (the work previously done
  here belongs at M04, not M00/M01)

## Milestone naming note

PLANS.md numbers milestones M00–M15. Earlier informal references to "Milestone 1"
ingestion are superseded: ingestion is the M04 end-to-end acceptance slice,
preceded by M00–M03 foundations.
