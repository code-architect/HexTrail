"""Use case for ingesting an accepted audit event."""

from dataclasses import dataclass
from datetime import datetime

from audit_system.domain.audit_event import AuditEvent
from audit_system.domain.exceptions import ConflictingAuditEventError
from audit_system.domain.value_objects import (
    Actor,
    ApplicationId,
    EventId,
    Resource,
    TenantId,
)
from audit_system.application.ports.repository import AuditRepository
from audit_system.application.ports.unit_of_work import UnitOfWork


@dataclass(frozen=True)
class AcceptanceReceipt:
    """Receipt returned after an event is accepted or identified as a duplicate."""

    event_id: str
    tenant_id: str
    application_id: str
    acceptance_status: str
    is_duplicate: bool
    content_signature: str


@dataclass(frozen=True)
class IngestAuditEventCommand:
    """Input to the ingest audit event use case."""

    tenant_id: str
    application_id: str
    event_id: str
    actor_id: str
    actor_name: str | None
    actor_type: str | None
    action: str
    resource_id: str
    resource_type: str | None
    occurred_at: datetime
    customer_payload: dict


class IngestAuditEventUseCase:
    """Accept an audit event durably, handling duplicates and conflicts."""

    def __init__(
        self,
        repository: AuditRepository,
        unit_of_work: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work

    def execute(self, command: IngestAuditEventCommand) -> AcceptanceReceipt:
        """Ingest the command as an audit event.

        Raises:
            ConflictingAuditEventError: Same key, different content.
        """
        tenant_id = TenantId(command.tenant_id)
        application_id = ApplicationId(command.application_id)
        event_id = EventId(command.event_id)

        actor = Actor(
            actor_id=command.actor_id,
            name=command.actor_name,
            actor_type=command.actor_type,
        )
        resource = Resource(
            resource_id=command.resource_id,
            resource_type=command.resource_type,
        )

        event = AuditEvent(
            event_id=event_id,
            tenant_id=tenant_id,
            application_id=application_id,
            actor=actor,
            action=command.action,
            resource=resource,
            occurred_at=command.occurred_at,
            customer_payload=command.customer_payload,
        )

        existing = self._repository.get_by_event_key(
            tenant_id=str(tenant_id),
            application_id=str(application_id),
            event_id=str(event_id),
        )

        if existing is not None:
            if existing.content_matches(event):
                return AcceptanceReceipt(
                    event_id=str(existing.event_id),
                    tenant_id=str(existing.tenant_id),
                    application_id=str(existing.application_id),
                    acceptance_status=existing.acceptance_status,
                    is_duplicate=True,
                    content_signature=existing.content_signature(),
                )
            raise ConflictingAuditEventError(
                f"Event {event_id} for tenant {tenant_id} and application "
                f"{application_id} already exists with different content."
            )

        self._repository.add(event)
        self._unit_of_work.commit()

        return AcceptanceReceipt(
            event_id=str(event.event_id),
            tenant_id=str(event.tenant_id),
            application_id=str(event.application_id),
            acceptance_status=event.acceptance_status,
            is_duplicate=False,
            content_signature=event.content_signature(),
        )
