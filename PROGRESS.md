# Progress

## Current position (per PLANS.md M00–M01)

The repository is at the documented starting point. Prior implementation
notes referenced "Milestone 1 ingestion" using `src/audit_system/` and
`POST /audit-events`; that work was removed because PLANS.md prescribes
`src/audit_platform/`, `POST /v1/events`, and 202 receipts, with ingestion as
the M04 end-to-end slice — not the starting point.

## M00 · Verify the existing starting point — IN_PROGRESS

Gate: V01 — current tree summary and first unfinished task.

Completed:
- Inspected repository root, git status, tracked files.
- Read REQUIREMENTS.md, ARCHITECTURE.md, PLANS.md, AGENTS.md, TESTING.md,
  README.md, DECISIONS.md.
- Confirmed PLANS.md is the M00–M15 execution plan (sections 1–7); M04 is the
  first end-to-end ingestion/search slice.
- Confirmed no application source, migrations, compose file, or CI exists yet.
- Removed premature `src/audit_system/` ingestion code (out-of-order vs plan).
- Created DECISIONS.md with D01–D09 and scope boundaries.

Remaining:
- Record M00 evidence checkpoint (tree summary, prerequisites for M01/M02).
- List missing prerequisites without creating an application.

## M01 · Make requirements executable — PENDING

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

Clean except tracked edits to ARCHITECTURE.md, PLANS.md, PROGRESS.md and new
DECISIONS.md. No application source, migrations, or tests present.
