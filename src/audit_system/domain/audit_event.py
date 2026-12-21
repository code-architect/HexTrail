"""Aggregate root for an accepted audit event.

Acceptance, archive, proof, and processing status are distinct and stored on
the event so that later processing (archiving, integrity anchoring) can proceed
independently of event acceptance.
"""

from datetime import datetime
from hashlib import sha256
from json import dumps

from .status import (
    ACCEPTANCE_STATUS_ACCEPTED,
    ARCHIVE_STATUS_PENDING,
    PROCESSING_STATUS_PENDING,
    PROOF_STATUS_PENDING,
)
from .value_objects import Actor, ApplicationId, EventId, Resource, TenantId


class AuditEvent:
    """An accepted audit event.

    Mutable processing status is kept separate from the immutable event data so
    that reprocessing never alters the accepted record.
    """

    def __init__(
        self,
        event_id: EventId,
        tenant_id: TenantId,
        application_id: ApplicationId,
        actor: Actor,
        action: str,
        resource: Resource,
        occurred_at: datetime,
        customer_payload: dict,
        acceptance_status: str = ACCEPTANCE_STATUS_ACCEPTED,
        archive_status: str = ARCHIVE_STATUS_PENDING,
        proof_status: str = PROOF_STATUS_PENDING,
        processing_status: str = PROCESSING_STATUS_PENDING,
        id: int | None = None,
    ) -> None:
        self.id = id
        self.event_id = event_id
        self.tenant_id = tenant_id
        self.application_id = application_id
        self.actor = actor
        self.action = action
        self.resource = resource
        self.occurred_at = occurred_at
        self.customer_payload = customer_payload
        self.acceptance_status = acceptance_status
        self.archive_status = archive_status
        self.proof_status = proof_status
        self.processing_status = processing_status

    def content_signature(self) -> str:
        """Return a canonical signature of the immutable event content.

        Used for duplicate detection: the same tenant/application/event ID with
        the same content must be detected as a duplicate. Statuses and the
        database id are deliberately excluded.
        """
        payload = {
            "event_id": str(self.event_id),
            "tenant_id": str(self.tenant_id),
            "application_id": str(self.application_id),
            "actor": {
                "actor_id": self.actor.actor_id,
                "name": self.actor.name,
                "actor_type": self.actor.actor_type,
            },
            "action": self.action,
            "resource": {
                "resource_id": self.resource.resource_id,
                "resource_type": self.resource.resource_type,
            },
            "occurred_at": self.occurred_at.isoformat(),
            "customer_payload": self.customer_payload,
        }
        canonical = dumps(payload, sort_keys=True, separators=(",", ":"))
        return sha256(canonical.encode("utf-8")).hexdigest()

    def is_accepted(self) -> bool:
        """Return True when the event has been accepted."""
        return self.acceptance_status == ACCEPTANCE_STATUS_ACCEPTED

    def content_matches(self, other: "AuditEvent") -> bool:
        """Return True when another event has identical content."""
        return self.content_signature() == other.content_signature()
