# Progress

## Current position

M00 is verified. M01.01–M01.04 are complete; next task: **M01.05**, freeze
canonicalization v1, proof v1 and independently checked reference vectors.
No application code has been created.

## M00 · Verify the existing starting point — VERIFIED

Gate: V01 — current tree summary and first unfinished task.

Checkpoint (2026-12-21, local Windows checkout):
- Root: `C:\Users\MSI 17\D_Drive\Code_Work\audit_log`; Git top-level resolves
  to this directory; branch `master`; HEAD `0e1ee90` (`Reset to documented
  M00/M01 starting point`).
- Before M00 edits the worktree and index were clean. No user changes were
  overwritten. M00 changes are the `.gitignore` and this progress record.
- Tracked root guidance/contracts include AGENTS.md, CLAUDE.md, README.md,
  REQUIREMENTS.md, ARCHITECTURE.md, PLANS.md, DECISIONS.md, TESTING.md,
  PROGRESS.md and `.env.example`. Root also has Dockerfile, pyproject.toml,
  docker-compose.yml, architecture diagrams, and Spec Kit configuration for
  Codex, Claude and Kilo. No `src/`, `tests/`, `migrations/` or `.github/`
  paths are tracked yet. No removal was performed in this task.
- Host: Windows 11 Home Single Language, x64, 23.7 GiB visible RAM; C: has
  461.3 GiB free. Git 2.56.1, Docker Compose 5.7.1 and Python 3.13 are
  installed. WSL reports Docker Desktop as its default distribution and that
  WSL1 is unsupported. Docker client is 29.9.3; server query failed because
  `dockerDesktopLinuxEngine` is unavailable. Thus Compose definitions can be
  inspected, but container-backed M02 checks need a running Docker engine.
- `.gitignore` now covers local environment files (while retaining the
  sanitized `.env.example`), Python/test caches, coverage, artifacts, backups,
  logs and common editor state. Existing `.venv` and `.env` exclusions remain.
- Evidence commands: `Get-Location`, `Get-ChildItem -Force`,
  `git rev-parse --show-toplevel`, `git status --short --branch`,
  `git diff --stat`, `git diff --cached --stat`, `git ls-files`,
  `git --version`, `wsl --status`, `docker version`, `docker compose version`,
  `Get-CimInstance Win32_OperatingSystem`, and `Get-PSDrive -PSProvider
  FileSystem`. Root, branch, inventory and resource checks succeeded;
  Docker server connectivity did not.
- M01 prerequisites: requirements, architecture, plan, decisions and test
  map are present. M02 prerequisites still to build: source/package, isolated
  test harness, migrations, CI and verified Compose runtime services.

Result: M00.01–M00.05 complete; current inventory supports the checkpoint.
M02 runtime limitation is recorded, not treated as an M00 failure. No tests
were expected or run for this read-only inventory milestone.

## M01 · Make requirements executable — IN_PROGRESS

### M01.01 — Requirements scenarios and ownership — VERIFIED

- Confirmed local development/evaluation as the selected track; recorded
  already in DECISIONS.md and retained cloud staging as opt-in.
- Added scenario, failure case, acceptance check and milestone/test owner for
  FR-01–FR-14 in REQUIREMENTS.md. Preserved priorities and open decisions.
- Mapped requirements to section 9 V-case IDs and named owning test suites;
  concrete test function names will be recorded when those suites are built.
- Check: `git diff --check` clean after edits. No runtime tests exist yet and
  M01.01 is a requirements-document change; no tests were run.

### M01.02 — Architecture baseline — VERIFIED

- Reviewed existing module/port boundaries and added section 4.0 with selected
  MySQL/Floci/Anvil adapters, trust boundaries, transaction units and recovery
  sources. Existing format and tenant isolation behavior remain as selected
  by D03/D04; this task introduces no behavioral redesign.
- Added focused acceptance, background and recovery authority diagrams.
  Corrected worker/storage roles and showed manifest/anchor jobs separately.
  Documented the independent payload path and independent validation of fencing.
- Manual review against the M01.02 checklist: all requested topics present.
  `git diff --check` exit 0. Diagrams were source-reviewed, not rendered.

### M01.03 — Versioned API and schemas — VERIFIED (static contracts)

- Owner: Codex; checkpoint date 2026-12-21; branch `master`, base `0e1ee90`.
  Prior working edits to README.md and other milestone files were preserved.
- Added `specs/openapi.yaml`: 41 operations, identity/permission requirements,
  response status codes, redaction and idempotency semantics, browser session
  and CSRF contracts. Added 28 versioned JSON schemas covering event, receipt,
  error, job, manifest, proof, status, queries and administration.
- Added 14 synthetic fixtures with declared outcomes, including invalid data,
  incompatible version, duplicate keys and cross-tenant scope. Manifest/proof
  fixtures are structural only; independent vectors remain M01.05 work.
- Added compatibility and semantic validation rules in `specs/README.md` and
  reproducible local checker `scripts/check_contracts.py`.
- V11 initial schema checks: `python scripts/check_contracts.py` exit 0,
  28 schemas / 41 operations / 14 fixtures passed. Checks cover JSON Schema
  validity, local references, unique operation IDs, path parameters and
  fixture outcomes. `git diff --check` exit 0.
  Sanitized local output: `artifacts/m01-contracts/static-check.txt` (ignored).
- Limitations: no full OpenAPI specification validator or diagram renderer
  installed/run; no runtime HTTP, tenant isolation, replay, persistence or
  cryptographic verification claimed. Check dependencies must be locked in
  M02. Role/state fixtures (M01.04), independent vectors (M01.05) and full
  examples/route walkthrough (M01.08) remain required for the M01 gate.
- Next exact task: M01.04; read `PLANS.md` sections 4.3–4.5 and implement
  the permission and transition fixtures before application scaffolding.

### M01.04 — Permission and transition fixtures — VERIFIED (static contracts)

- Owner: Codex; checkpoint 2026-12-21T08:18:02Z; branch `master`, base
  `b46f849`. Worktree was clean before this task. No migrations or application
  behavior changed; D03/D04 and PLANS.md sections 4.3–4.5 govern the fixtures.
- Added versioned `permissions.json`, `transitions.json`,
  `authorization-cases.json` and `transition-cases.json` under
  `specs/fixtures/v1/`. Ten human/service roles and 15 state machines record
  legal predecessors, owner, required permission, guards, commit unit, allowed
  retry policy and terminal conditions. Includes expiration, suspension,
  unknown outcomes, holds and reorganization.
- Added `scripts/check_lifecycle.py` and integrated it into the existing
  contract checker. Checks cover API permission ownership, grant ceilings,
  tenant/app/installation boundaries, status-schema agreement, graph
  reachability, terminal states and negative authorization/guard scenarios.
- Clarified suspended-tenant service processing, held-state restoration,
  local retention disabled, and successor dispatches after SENT in
  `specs/README.md`; linked the fixtures from ARCHITECTURE.md.
- V11 static contract checks: `python scripts/check_contracts.py` exit 0:
  28 schemas, 41 API operations, 14 M01.03 fixtures, 10 roles, 15 machines,
  35 authorization cases and 118 transition cases pass. Sanitized evidence:
  `artifacts/m01-04/static-check.txt` (ignored). `git diff --check` exit 0.
- Limits: outcomes evaluate synthetic trusted guard facts only. No runtime
  tenant isolation, expired-lease race, database rollback, provider reorg or
  external-effect replay is claimed. Those gates require M03–M09 integration
  checks. The remaining M01 tasks are still required before its gate passes.
- Next exact task: M01.05; read PLANS.md sections 4.2/4.6 and the V11/V26
  contracts, then freeze reference fixtures using independent expected values.

Contracts: OpenAPI, event/receipt/error/job/manifest/proof schemas, role
matrix, state transitions, canonicalization v1, proof v1, reference vectors,
threat model, decision log.

## Not yet started

- M02: runnable local foundation (Compose, migrations, probes, CI, tests)
- M03: installation, identity, tenant administration
- M04: first usable ingestion/search slice
- M05–M15: async delivery, sealing, archive, anchoring, recovery, journeys,
  qualification, release

## Open decisions

All recorded in DECISIONS.md (D01–D09). None block safe local M00/M01 work.

## Working tree

M01.04 changes architecture/progress and the contract fixture documentation,
adds four lifecycle/permission fixture files and the lifecycle checker, and
extends the existing contract check entry point. No application source or
migrations have been added.
