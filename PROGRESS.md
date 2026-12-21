# Progress

## Current position

M00 is verified. **M01 is VERIFIED at specification level**: M01.01–M01.08
complete; V01/V11/V26 specification checks pass. Next task: **M02.01**,
qualify selected dependency/image lifecycle, licensing and platform compatibility
and establish a reproducible lock before application scaffolding.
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

## M01 · Make requirements executable — VERIFIED (specification only)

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

### M01.05 — Frozen canonicalization and proof vectors — VERIFIED (specification)

- Owner: Codex; checkpoint 2026-12-21T08:28:04Z; branch `master`, base
  `ef3905a`. Worktree was clean before this task. D04 / PLANS.md 4.2 and 4.6
  are preserved; no tenant, envelope or proof behavior change was introduced.
- Added `specs/canonicalization-v1.md`, `specs/proof-v1.md` and frozen vectors
  under `specs/fixtures/v1/vectors/`. Added LF attributes to preserve exact
  fixture bytes on Windows. The canonical reference is exactly 257 bytes with
  no trailing newline and matches all four published plan digest values.
- `scripts/generate_vectors.mjs` produces the expected values using standard
  Node crypto and ECMAScript serialization with explicit UTF-16 key sorting.
  `scripts/check_vectors.py` independently recomputes using rfc8785 0.1.4 and
  hashlib. The checker never regenerates expected output. The Node `--check`
  mode compares all frozen files without writing them.
- Added schema-valid five-event manifest and odd-last-leaf inclusion fixtures,
  registered with the existing contract checks. Canonical manifest digest is
  frozen separately. The earlier zero-filled fixtures remain structural only.
- V11/V26 specification evidence: 12 canonical cases cover reordered keys,
  equivalent offsets, Unicode/UTF-16 sorting, escaping, integer boundaries,
  fractional time and altered content. Seven tree/batch cases cover sizes
  1/2/3/5/8 and a 3+5 batch split with all 27 inclusion paths checked. Twenty-seven
  rejected cases cover invalid input, altered scope/sequence/content/predecessor,
  wrong path structure, missing/reordered members, broken batch join and empty
  batches. No production cryptographic implementation was added.
- Commands (all exit 0): `python scripts/check_contracts.py`,
  `node scripts/generate_vectors.mjs --check`, `git diff --check`.
  Existing 28 schemas, 41 API operations, 16 envelope/schema fixtures, 35 role
  authorization cases and 118 lifecycle cases also pass.
- Environment: Python 3.13.15, Node v24.20.0; rfc8785 0.1.4 installed only
  under ignored `artifacts/m01-05/python-tools` using
  `python -m pip install --target artifacts/m01-05/python-tools rfc8785==0.1.4`.
  Python checks used `$env:PYTHONPATH = (Resolve-Path
  artifacts/m01-05/python-tools).Path`. The pinned extra requirement is in
  `specs/vector-requirements.txt`; full tooling lock remains M02.
- Evidence: `artifacts/m01-05/python-check.txt` and `node-check.txt` (ignored).
  Limitations: no HTTP/resource-limit enforcement, real identity, SQL
  acceptance, archive round-trip, signer, RPC, reorg or restored-state test
  is claimed. These fixtures establish functional correctness and byte-level
  interoperability at specification level only.
- Next exact task: M01.06; threat-model every documented trust boundary and
  map harmful outcomes to prevention/detection before and after anchoring.

### M01.06 — Trust boundaries and threat model — VERIFIED (design review)

- Owner: Codex; checkpoint 2026-12-21T08:41:07Z; branch `master`, base
  `1210d4d`. Worktree was clean at task start. No change to tenant isolation,
  event format, proof behavior or accepted decisions was introduced.
- Added `docs/security/threat-model.md`: ten requested boundaries (producer,
  browser, operator, queue, database, archive, signer, external RPC, recovery
  site and build chain), asset/actor capabilities and 24 stable threat IDs.
- Each threat records harmful outcomes, specified prevention/detection,
  role ownership and planned V-case evidence. The assurance table distinguishes
  protections before and after independent anchoring, including confidentiality,
  deletion/availability, producer truth, continuity and verification freshness.
- Explicit residual limits: local host controls the development chain and all
  local copies; coordinated replacement of every trusted source may be
  undetectable; producer truth and omitted pre-submission actions need external
  evidence; a root cannot restore missing payloads or cancel an already-sent
  transaction. These are assurance limits, not new product behavior.
- Linked the model from ARCHITECTURE.md and `specs/README.md`. Retained D03–D09
  production choices as open and recorded a D01 naming discrepancy between
  PLANS.md and DECISIONS.md for M01.07 to reconcile without overwriting decisions.
- V01 specification review: manual comparison against M01.06, architecture,
  permission/lifecycle contracts, requirements and V-case definitions.
  Inline Python reference review (`python -` through PowerShell stdin), exit 0:
  10 boundaries, 24 unique threats, 7 valid source links, 59 defined V-case
  references and 2 valid entry links. Evidence:
  `artifacts/m01-06/document-check.txt` (ignored). `git diff --check` exit 0.
- Checks not run: runtime security/fault tests and unchanged contract/vector
  suites. This is a documentation-only task. Listed V-cases identify future
  implementation evidence; no control was marked runtime verified and M01's
  overall gate still requires M01.07/M01.08.
- Next exact task: M01.07; read its D01–D09 table plus DECISIONS.md, enumerate
  selected/deferred profiles and distinguish local fixture/support defaults
  from values requiring deployment approval or measured evidence.

### M01.07 — Decisions, profiles, workload and support — VERIFIED (specification)

- Owner: Codex; checkpoint 2026-12-21T08:52:44Z; branch `master`, base
  `86891d0`. Worktree was clean before this task; no source was moved or added.
- Reconciled PLANS.md D01–D09 with DECISIONS.md through an explicit register.
  SCOPE-01 supplies the plan's scope/publication decision while preserving
  historical D01 package naming. Publication/license remains undecided.
- D10 explicitly maps future source to AGENTS.md/constitution locations:
  `src/audit_system/`, with ports in `application/ports/`. This supersedes only
  the previous package/port placement, resolves the conflicting template and
  updates PLANS.md/ARCHITECTURE.md tables. HTTP, tenant, event, canonicalization
  and proof contracts are unchanged; M02 import/wiring checks must use D10.
- Added `docs/local-profile.md`, `specs/fixtures/v1/local-profile.json` and
  `specs/fixtures/v1/local-performance.json`. Ten required local components are
  selected for implementation; all 11 optional profiles are explicitly off /
  deferred with reasons, revisit milestones and activation checks. Flags are
  not claimed to exist in application configuration.
- The workload specification records seed, isolated three-tenant/two-app
  dataset, body sizes, 70/10/15/5 operation mix, noisy-tenant split, baseline /
  bounded ramp / trials / burst / 30-minute soak, controlled outages,
  resource safety caps and required measurements/reconciliation. No dataset
  generator, workload or benchmark ran. Service-target fields remain null.
- The support matrix separates selected version families from exact pending
  pins and historical M00/M01.05 host/tool observations. Docker's M00 failure
  is not presented as a current check. Runtime compatibility remains unverified;
  exact releases, image digests and full dependency lock belong to M02/first use.
- Existing production choices (identity, real data/retention, external chain,
  deployed providers, budgets, regional recovery and release ownership/rights)
  have explicit later gates; none blocks synthetic offline/local development.
  A working engine and capability/pin checks remain local M02 prerequisites.
- V01 static/manual review against M01.07 and plan sections 2/4.5/8:
  `python artifacts/m01-07/review.py` exit 0; verified decision IDs/crosswalk,
  active path mapping, 10 selected components, 11 disabled optional profiles,
  fixture arithmetic/bounds, unset targets, 20 local links and defined V-cases.
  Evidence script/output: `artifacts/m01-07/review.py` and `review.txt` (ignored).
  `git diff --check` exit 0.
- No runtime, performance or production-support qualification was performed.
  Unchanged identity/lifecycle/vector suites were not rerun for this document /
  new-fixture-specification task. Linked the profile from architecture/specs
  docs and closed the threat model's decision-label follow-up.
- Next exact task: M01.08; use `python scripts/check_contracts.py` and
  `node scripts/generate_vectors.mjs --check` with the documented dependencies,
  then review success, conflicting retry, revoked user, failed destination and
  DR gap against the full schema/route/permission/state contracts. The M01 gate
  remains open until that walkthrough and its corrections are complete.

### M01.08 — Contract and five-flow review — VERIFIED (specification)

- Owner: Codex; checkpoint 2026-12-21T09:23:42Z; branch `master`, base
  `0e49e12`. Worktree was clean at task start. No application, migrations,
  container service, live signer or recovery deployment was created.
- Added `specs/review-m01.md`, five machine-readable walkthroughs and targeted
  review cases. Reviewed success, conflicting retry, revoked user, failed
  destination and DR gap against schemas, route permissions and state edges.
  Synthetic guard/context facts are assumptions, not observed runtime effects.
- Recorded D11 before interface corrections: platform initial-admin bootstrap;
  own-tenant provisioning administration; explicit control-view permission OR;
  separate 5000-row export selector; honest checked verification reports;
  safe default event metadata; delegated role ceilings/no self-escalation;
  service observations, partition holds and exhausted-lease outcomes;
  bounded list parameters; grant-specific pending proof/archive projections.
- Updated root worked status examples, permission/lifecycle fixtures and
  OpenAPI. Earlier edge IDs and historical evidence remain. Event envelope,
  immutable receipt, canonical/proof construction and all frozen vector files
  are unchanged; `git diff --name-only -- specs/fixtures/v1/vectors` is empty.
- Added `scripts/check_review.py` and integrated full OpenAPI 3.1 validation,
  declared walkthrough checking, negative regressions, documentation examples
  and coverage binding. Gate conditions in the existing checker now use
  explicit checks rather than assertions that Python optimization can disable.
- Added `specs/coverage-map.json`: all 14 requirement rows/priorities/full
  V-case families match PLANS.md, actual static check callables/Node command
  exist, runtime test names remain empty/NOT_IMPLEMENTED. Corrected incomplete
  case-family references in REQUIREMENTS.md. M02 must create/register real
  suites rather than counting these declarations as runtime passes.
- Updated README.md, TESTING.md and specs instructions with actual offline
  check entry points and `specs/review-requirements.txt`. Review dependencies
  are pinned direct tools; full transitive/platform/runtime locking is M02.
- Commands/results (all final exit 0): `python scripts/check_contracts.py`:
  33 schemas, 42 operations, 16 existing schema fixtures, 10 roles, 15 machines,
  40 authorization cases, 152 transition cases; 12 canonical cases, 7 trees /
  batch cases and 27 rejection cases; full OpenAPI 3.1; five flows / 68 steps,
  10 schema regressions, 10 route-role cases and six root JSON examples.
  `node scripts/generate_vectors.mjs --check`: independent values match.
  Inline Python documentation review: 27 local links valid.
  `git diff --check`: clean (Git reports normal LF/CRLF notices).
- Tool environment: Python 3.13; rfc8785 0.1.4 from ignored M01.05 target;
  openapi-spec-validator 0.7.2 installed with
  `python -m pip install --target artifacts/m01-08/python-tools openapi-spec-validator==0.7.2`.
  Final checks used `$env:PYTHONPATH = @((Resolve-Path
  artifacts/m01-08/python-tools).Path, (Resolve-Path
  artifacts/m01-05/python-tools).Path) -join [IO.Path]::PathSeparator`.
  Exact observed package versions are in `artifacts/m01-08/versions.txt`.
- Failure evidence/repairs: baseline legacy checks passed; pre-correction
  regressions exited 1 for four permissive schema cases (retained in
  `before-corrections.txt`). The validator shortcut initially failed local-ref
  resolution; the explicit validator class/base URI passed. Fixture assembly
  initially failed on Windows default decoding; explicit UTF-8 repaired it.
  Coverage initially failed on FR-02's omitted intermediate range IDs; Unicode
  range expansion repaired it. No failing check was waived or treated as pass.
- Sanitized evidence under ignored `artifacts/m01-08/`: baseline-contracts.txt,
  before-corrections.txt, final-contracts.txt, final-node.txt, versions.txt.
  Review report documents corrections C01–C11 and their runtime follow-through.
- M01 gate disposition: V01/V11/V26 **PASS for specification only**. Earlier
  M00/M01 checklist status is synchronized with the verified ledger. Actual
  HTTP scope enforcement, revocation races, SQL atomicity, destination replay,
  CSV/client behavior, load and recovery/fencing remain unrun at M03–M15 gates.
  No production qualification or full OpenAPI implementation is claimed.
- Next exact task: M02.01; read PLANS.md M02, the local support matrix and
  D02/D10/D11; inspect current tools/engine and verify exact supported versions,
  licenses, platform compatibility and lock/install procedure. Stop at the
  authorized task/milestone boundary and preserve existing local state.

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

Recorded in DECISIONS.md with the plan's D01–D09 crosswalk, SCOPE-01 and the
active source mapping D10. Deployment-specific approvals remain pending at
their recorded gates; none blocks the selected synthetic local work.

## Working tree

M01.08 updates draft response/role/state contracts and review tooling/docs;
adds walkthrough/regression fixtures, the coverage map and direct review-tool
requirements. Frozen vector fixtures, application source and migrations are
unchanged. No unrelated edits were present at task start.
