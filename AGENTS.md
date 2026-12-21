# AGENTS.md

## Project

This is a Python multi-tenant audit logging platform using Hexagonal
Architecture. It ingests, queries, and verifies audit events.

## Task scope

- Read the relevant sections of `REQUIREMENTS.md` for expected behavior,
  `ARCHITECTURE.md` for design, and `PLANS.md` for milestone scope.
- Implement the requested task and preserve unrelated changes.
- If a task requires changing tenant isolation, audit event format, or
  integrity proof behavior, raise the design decision before editing.

## Code placement

- Put business rules in `src/audit_system/domain/`.
- Put use cases and ports in `src/audit_system/application/`.
- Put Flask routes, CLI commands, and queue consumers in `adapters/inbound/`.
  They validate and translate input, then call application use cases.
- Put MySQL, SQS, S3, and blockchain integrations in `adapters/outbound/`.
- Keep Flask, SQLAlchemy, boto3, and Web3 imports out of the domain and
  application layers. Access external systems through outbound ports.

## Audit platform rules

- Derive tenant context from authenticated, authorized identity. Scope
  tenant-owned reads and writes to that tenant, including in workers.
- Treat accepted audit event data as append-only during normal operation.
  Keep mutable processing status separate from the event data.
- Make ingestion and worker retries idempotent. Reprocessing the same
  event for the same tenant must not create duplicate audit records.
- Keep raw audit payloads and credentials out of application logs.
  Publish only the proof data specified in `ARCHITECTURE.md` on-chain.

## Local verification

- Use the local commands documented in `README.md` and `TESTING.md`.
- When changing tenant-scoped access, check that Tenant A cannot read or
  modify Tenant B's data. When changing retry behavior, check replay.
- Report what changed, which checks ran, their results, and any checks
  you could not run.

## Python Coding Standards

### Naming

- Use snake_case for functions, variables, and modules.
- Use PascalCase for classes.
- Use UPPER_CASE for constants.
- Choose descriptive names that explain their purpose.

### Functions

- Use type hints for function parameters and return values.
- Keep functions focused on one clear responsibility.
- Use explicit names for parameters and return values.
- Avoid deeply nested logic when a clear alternative exists.

### Classes

- Give each class a clear responsibility.
- Add type hints to public methods.
- Inject external dependencies through the constructor
  when appropriate.
- Keep database and framework-specific code in adapters.

### Documentation

- Add a short docstring to public classes and functions.
- Explain what the function does and any important behavior.
- Document parameters, return values, and exceptions
  when they are not obvious.
- Add comments to explain important decisions or
  non-obvious logic.

### Error Handling

- Raise specific exceptions with clear messages.
- Do not silently ignore errors.
- Do not include credentials or sensitive audit payloads
  in error messages or logs.

### Code Example

Follow this general style:

```python
class AuditEventValidator:
    """Validate audit events before ingestion."""

    def validate(self, event: AuditEvent) -> None:
        """Validate the required fields of an audit event.

        Args:
            event: The audit event to validate.

        Raises:
            InvalidAuditEventError: If the event is invalid.
        """
        if not event.event_id:
            raise InvalidAuditEventError(
                "The audit event must have an event ID."
            )
```
