<!--
Sync Impact Report
- Version change: 0.0.0 (placeholder scaffold, no version recorded) -> 0.1.0 (initial adoption)
- Modified principles: none (no prior adopted principles); five principles established from AGENTS.md
- Added sections: "Architecture and Change Constraints"; "Development Workflow and Verification"; "Open Questions" under Governance
- Removed sections: none
- Follow-up TODOs: RATIFICATION_DATE is unknown; ARCHITECTURE.md, REQUIREMENTS.md, PLANS.md, TESTING.md, DECISIONS.md, PROGRESS.md, and CLAUDE.md are empty stubs, and no architecture diagram was found.
-->

# Multi-Tenant Audit Logging Platform Constitution

## Core Principles

### 1. Hexagonal Architecture with Strict Dependency Direction
The project is a Python multi-tenant audit logging platform using Hexagonal
Architecture. Business rules belong in `src/audit_system/domain/`; use cases
and ports belong in `src/audit_system/application/`; inbound adapters (Flask
routes, CLI commands, and queue consumers) validate and translate input before
calling application use cases; outbound adapters integrate MySQL, SQS, S3, and
blockchain. Flask, SQLAlchemy, boto3, and Web3 imports must remain out of the
domain and application layers; external systems are accessed only through
outbound ports. This keeps the core independent of infrastructure and preserves
the existing architecture.

### 2. Tenant Isolation Derived from Authenticated, Authorized Identity
Tenant context must be derived from an authenticated, authorized identity.
Every tenant-owned read and write must be scoped to that tenant, including
operations performed in workers. Tenant A must not be able to read or modify
Tenant B's data. This is a non-negotiable constraint; changing it requires a
design decision before implementation.

### 3. Append-Only Audit Event Data with Separate Mutable Status
Accepted audit event data is append-only during normal operation. Mutable
processing status must be kept separate from the event data. This preserves the
integrity of accepted events while allowing processing state to change.

### 4. Idempotent Ingestion and Worker Retries
Ingestion and worker retries must be idempotent. Reprocessing the same event
for the same tenant must not create duplicate audit records. This makes retries
safe without requiring callers to deduplicate.

### 5. Restricted On-Chain Publication and Log Hygiene
Raw audit payloads and credentials must be kept out of application logs. Only
the proof data specified in ARCHITECTURE.md may be published on-chain. This
limits sensitive data exposure and keeps on-chain publication limited to the
defined proof data.

## Architecture and Change Constraints

- The hexagonal boundary is fixed: the domain and application layers must not import Flask, SQLAlchemy, boto3, or Web3, and external systems are accessed only through outbound ports.
- Any change to tenant isolation, the audit event format, or integrity proof behavior must raise the design decision before editing.
- Preserve the existing architecture and unrelated changes.
- Do not claim behavior that is not documented or implemented. Where repository documents are empty, record an open question instead of asserting a requirement.

## Development Workflow and Verification

- Use the local commands documented in README.md and TESTING.md.
- When changing tenant-scoped access, verify that Tenant A cannot read or modify Tenant B's data.
- When changing retry behavior, verify replay and idempotency: reprocessing the same event for the same tenant must not create duplicate audit records.
- Report what changed, which checks ran, their results, and any checks that could not be run.

## Governance

This constitution is the project's governing statement of principles. It is a
governance document and does not by itself authorize feature implementation or
code generation.

### Amendment Procedure

- Propose the change with its rationale and the principles affected.
- Update this constitution and its version according to the versioning policy.
- Obtain review and approval before adoption.

### Versioning Policy

- MAJOR: backward-incompatible governance or principle removals or redefinitions.
- MINOR: a new principle or section, or materially expanded guidance.
- PATCH: clarifications, wording, typo fixes, or non-semantic refinements.

### Compliance Review

- Reviews verify compliance with these principles.
- Use AGENTS.md for runtime development guidance.

### Open Questions

- What is the official project display name? "Multi-Tenant Audit Logging Platform" is inferred from AGENTS.md.
- What is the ratification date? It is not recorded in the repository.
- ARCHITECTURE.md, REQUIREMENTS.md, PLANS.md, TESTING.md, DECISIONS.md, PROGRESS.md, and CLAUDE.md are empty (0-byte) stubs, and no architecture diagram was found. Which documents and diagram are the authoritative sources?
- Which proof data, and which blockchain, may be published on-chain, as referenced by ARCHITECTURE.md?
- What are the exact local test and verification commands, given that README.md contains only a document list and TESTING.md is empty?

**Version**: 0.1.0 | **Ratified**: TODO(RATIFICATION_DATE): the original adoption date is not recorded in the repository | **Last Amended**: 2026-12-20