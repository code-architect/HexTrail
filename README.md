# Audit Logging & Integrity Framework

A self-hosted, multi-tenant framework for collecting, searching, and verifying audit events.

The project is designed for organizations that want to run the platform in their own environment and manage their own tenants, applications, users, access rules, and retention policies. It accepts audit events with durable receipts, provides tenant-scoped search and CSV export, and processes archival and integrity proofs asynchronously.

> **Project status:** Architecture and implementation planning are in progress. The features described below are the intended design. They should not be treated as implemented or production-ready until the corresponding code and tests are available.

## Why this project exists

Applications create audit records in different formats and store them in different places. This makes it difficult to search across systems, restrict access by tenant, recover events after processing failures, and provide evidence that stored records have not changed.

This project aims to provide a self-hosted foundation for those needs, with clear status for event acceptance, archival, and integrity verification.

## Planned capabilities

- Accept and validate audit events through an API.
- Resolve tenant and application scope from authenticated credentials.
- Return a durable receipt only after the event and its processing intent are committed.
- Handle repeated submissions idempotently and report conflicting content.
- Search and export events within the caller’s authorized scope.
- Process event archival and integrity proofs asynchronously.
- Track archival and proof status separately.
- Retry and reconcile interrupted work without losing accepted events.
- Support authorized inspection and replay of failed work.
- Run locally with Docker Compose and synthetic development data.

## Architecture

The proposed design is a Python hexagonal modular monolith. API, command-line, browser, relay, and worker processes use the same application core. Database, queue, archive, and proof-provider integrations sit behind interfaces so they can be tested and changed independently.

The local development design proposes Flask, MySQL, SQLAlchemy, Floci for local AWS-compatible APIs, and Foundry Anvil for a local development chain. These choices are proposals and must be confirmed through implementation and compatibility tests.

The project is not intended to store customer payloads on a public blockchain. The proposed proof flow anchors opaque batch identifiers and cryptographic roots. Provider status and verification results must be reported with their evidence and limitations.

## Project documents

- [ARCHITECTURE.md](ARCHITECTURE.md) — system components, data flow, boundaries, and deployment design.
- [PLANS.md](PLANS.md) — milestones, implementation tasks, acceptance tests, and recovery work.
- REQUIREMENTS.md — product requirements and acceptance criteria.
- AGENTS.md — repository instructions for coding agents.
- PROGRESS.md — verified implementation progress and the next task.
- DECISIONS.md — recorded architecture and product decisions.

Some documents may not yet exist in the repository. Check the project status before relying on them.

## Getting started

The application is not ready to run yet. Once the local development stack is implemented, this section should provide verified setup commands, required tools, configuration steps, test instructions, and a working demonstration.

For now, start with the project plan and verify the repository’s current state before making changes.

## Security and data

Use synthetic data for local development. Do not commit credentials, real customer records, private keys, or production configuration. Tenant isolation, authentication, retention, and recovery behavior must be verified by tests before the system is used with sensitive data.

## License

The project is intended to be free to use. Its source publication and software license have not yet been decided. No reuse or redistribution terms are granted by this README. Add the chosen license before distributing the project.


.venv\Scripts\Activate.ps1
