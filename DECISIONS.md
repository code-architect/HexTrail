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

**M01.07 status:** The package/port placement portion below is historical and
is superseded by D10 to follow AGENTS.md. The `/v1/events` and immutable 202
receipt decisions remain active. This D01 heading is preserved for existing
references; the plan's scope/publication D01 maps to SCOPE-01 below.

**Decision:** Python package `src/audit_platform/` (not `src/audit_system/`),
Flask entry `POST /v1/events` (not `POST /audit-events`), HTTP 202 receipts
(opaque `event_ref`, `receipt_id`) rather than 201 acceptance receipts.

**Original rationale:** PLANS.md §4.1 originally used `src/audit_platform/*` as template paths;
§4.2 fixes `POST /v1/events` and the 202 receipt shape with `event_ref` and
`status_url`. The earlier throwaway `audit_system`/`/audit_events`/201 code
was removed because it diverged from these contracts.

**Compatibility at original decision:** No supported application package
existed. Future formats are versioned and must not silently change meaning;
the active package mapping is now D10.

## D02 — Stack and compatibility

**Decision:** Python 3.12 container, Flask 3, SQLAlchemy 2, PyMySQL, supported
MySQL 8 release, Floci (`floci:4566`) as the default local AWS emulator,
Foundry/Anvil for the local development chain. Pin compatible patches and
digests in M02.

**Why:** PLANS.md D02 and ARCHITECTURE §4.1 select this stack; §3 resolves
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

**Why:** PLANS.md D05 and ARCHITECTURE §§1/4.5 / REQUIREMENTS NFR-02.

**Compatibility impact:** Required before real customer data, archival locks,
or destructive retention.

## D06 — Proof target

**Decision:** Development chain only by default (Anvil, chain ID 31337).
Record chain identity, registry, confirmations, signing controls, and provider
trust.

**Why:** PLANS.md D06 and ARCHITECTURE §§4.5–4.6. Any external chain or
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

## SCOPE-01 — Scope and publication rights (PLANS.md D01)

**Decision:** Free, customer-operated installation with organization-managed
tenants and the selected local evaluation track. Source publication, license
and distribution rights remain undecided. No source publication or customer
release is authorized by this local selection.

**Why:** PLANS.md sections 2/5 and REQUIREMENTS.md sections 4/8 distinguish the
product scope from deployment costs, licensing and release approval.

**Compatibility impact:** No change to the product contract or permission
model. Resolve licensing/publication before distribution; V63–V65 include the
corresponding handoff evidence. This fills the missing scope decision without
renumbering the older package-naming D01 entry.

## D10 — Active repository path mapping

**Decision:** Follow AGENTS.md and the adopted constitution: business rules in
`src/audit_system/domain/`, use cases and core-owned ports in
`src/audit_system/application/` (ports in `application/ports/`), adapters in
`src/audit_system/adapters/`, and wiring in `src/audit_system/bootstrap/`.
This supersedes only the package/port placement in the historical D01 and maps
the earlier `audit_platform` template paths in the plan and architecture.

**Why:** The governing project instructions explicitly require these locations.
No application package or migration exists yet, so M02 can start consistently
without moving user source or weakening the dependency boundaries.

**Compatibility impact:** No event, tenant, canonicalization, proof, HTTP route
or receipt change; the frozen fixtures stay v1. Future imports and entry points
must use this mapping. M02 architecture/import checks (V01/V49) must reject
framework dependencies in domain/application and verify adapter wiring. No
deleted experimental implementation is restored.

## M01.07 decision register and readiness

`SELECTED` means accepted for local design, `PROVISIONAL` means a starting
experiment value, `OBSERVED` means historical tool evidence, and `PENDING`
means approval or qualification is still required. A local selection is not
production approval. Execution results remain authoritative in PROGRESS.md.

| Plan decision | Active record / local selection | Remaining gate and owner role |
|---|---|---|
| D01 Scope and rights | SCOPE-01; SELECTED local customer-operated evaluation | PENDING license/publication/distribution choice before release; adopter/release owner |
| D02 Stack and compatibility | D02; SELECTED reference families; exact runtime patches/digests PENDING M02 | Lock compatible dependencies/images and verify capabilities/upgrades; platform owner |
| D03 Tenant and human identity | D03 plus M01.04 role/lifecycle fixtures; SELECTED synthetic service tokens and local sessions | PENDING real onboarding, IdP/MFA choice and live revocation evidence; identity/security owner |
| D04 Data contract | D04; SELECTED frozen v1 schemas/bytes/vectors | M01.08 complete walkthrough, M04 acceptance and later runtime evidence; application/evidence owner |
| D05 Privacy and retention | D05; SELECTED synthetic data, holds and no automatic purge | PENDING prohibited-field policy, real data, storage locks and destructive lifecycle approval; tenant policy/security owner |
| D06 Proof target | D06; SELECTED local Anvil, chain ID 31337 and local confirmation fixture | PENDING external chain/deployment, signer and provider qualification/funding approval; signer/adopter owner |
| D07 Capacity and failure budgets | D07; PROVISIONAL `specs/fixtures/v1/local-performance.json` | PENDING M11 measurement and stakeholder-approved budgets; platform/product owner |
| D08 Deployment and DR | D08; SELECTED single local installation and isolated recovery rehearsal | PENDING live sites, residency, independent authority, key/identity recovery and RPO/RTO; recovery/adopter owner |
| D09 Release ownership | D09; roles identified, named release operator/contact PENDING | Named owners, support window and escalation before customer release; release owner |

Additional repository mapping: historical D01 package choice → D10. The full
[local profile and support matrix](docs/local-profile.md) records selected
services, all deferred optional profiles, observed tools and qualification gates.
Its [machine-readable selection](specs/fixtures/v1/local-profile.json) and
[performance fixture](specs/fixtures/v1/local-performance.json) are specifications,
not executable deployment configuration or benchmark results.

All unresolved production choices have an explicit later gate. They do not
block M01.08's offline review or a synthetic, loopback-only local build using
development keys. Dependency locking and a functioning container engine still
need M02 verification; the M00 daemon failure is an earlier observation, not a
claim about the current Docker process. Package placement is resolved by D10.

## D11 — M01.08 draft contract corrections

**Decision:** Before application implementation, align the draft interfaces
with the existing onboarding, status and retry rules. Expose a platform-only
initial-tenant-admin bootstrap command; allow explicitly granted tenant
administration during PROVISIONING so policy/app setup can precede activation;
keep ordinary ingestion/reads denied until tenant and app are ACTIVE. Preserve
tenant and installation scope checks, and the one-initial-admin invariant.

Separate export selection from search pagination, require evidence metadata
and valid components for a VERIFIED report, and make worker-owned observations,
automatic partition holds and exhausted-lease outcomes expressible in the
transition fixtures. Add explicit permission alternatives only where the
existing platform and tenant administrator roles share a control-plane view.
Default event views use a safe metadata projection; pending proof/archive
responses return only the projection authorized by that resource's grant.

**Why:** M01.08 found onboarding deadlock, unreachable platform bootstrap,
200-row export selection despite the 5000-row contract, incomplete verification
reports and missing worker/recovery edges. The review and regression fixtures
are in `specs/review-m01.md` and `specs/fixtures/v1/walkthroughs.json`.

**Compatibility impact:** These are corrections to draft API/role/state
contracts before there is an application or persistent customer data. The
accepted event envelope, tenant boundary, immutable receipt, canonicalization
and proof v1 bytes/algorithms do not change. No frozen vector is regenerated.
V01/V11/V26 specification checks must pass again; runtime gates remain pending.

## Scope boundaries

Excluded from v1: centralized SaaS tenancy, billing, public raw logs, a
general third-party plugin SDK, legal certification, unconditional chain
finality. Free distribution does not decide source publication or license.

## Milestone gate reference

- M00: verified inventory/baseline; see PROGRESS.md for evidence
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
