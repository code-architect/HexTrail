"""Audit repository port."""

from typing import Protocol

from audit_system.domain.audit_event import AuditEvent


class AuditRepository(Protocol):
    """Store and retrieve audit events within a tenant scope."""

    def add(self, event: AuditEvent) -> None:
        """Persist a new audit event."""

    def get_by_event_key(
        self,
        tenant_id: str,
        application_id: str,
        event_id: str,
    ) -> AuditEvent | None:
        """Retrieve an accepted event by tenant/application/event ID."""

    def exists(
        self,
        tenant_id: str,
        application_id: str,
        event_id: str,
    ) -> bool:
        """Return True when an event exists for the given key."""
