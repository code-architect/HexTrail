"""Immutable value objects for audit events."""


class EventId:
    """A stable, tenant- and application-scoped identifier for an audit event."""

    def __init__(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Event ID must not be empty.")
        self.value = value.strip()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EventId):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __str__(self) -> str:
        return self.value


class TenantId:
    """The tenant that owns an audit event."""

    def __init__(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Tenant ID must not be empty.")
        self.value = value.strip()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TenantId):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __str__(self) -> str:
        return self.value


class ApplicationId:
    """The application that produced an audit event."""

    def __init__(self, value: str) -> None:
        if not value or not value.strip():
            raise ValueError("Application ID must not be empty.")
        self.value = value.strip()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ApplicationId):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __str__(self) -> str:
        return self.value


class Actor:
    """The actor that performed the audited action."""

    def __init__(
        self,
        actor_id: str,
        name: str | None = None,
        actor_type: str | None = None,
    ) -> None:
        if not actor_id or not actor_id.strip():
            raise ValueError("Actor ID must not be empty.")
        self.actor_id = actor_id.strip()
        self.name = name.strip() if name else None
        self.actor_type = actor_type.strip() if actor_type else None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Actor):
            return NotImplemented
        return (
            self.actor_id == other.actor_id
            and self.name == other.name
            and self.actor_type == other.actor_type
        )

    def __hash__(self) -> int:
        return hash((self.actor_id, self.name, self.actor_type))


class Resource:
    """The resource that was acted upon."""

    def __init__(
        self,
        resource_id: str,
        resource_type: str | None = None,
    ) -> None:
        if not resource_id or not resource_id.strip():
            raise ValueError("Resource ID must not be empty.")
        self.resource_id = resource_id.strip()
        self.resource_type = resource_type.strip() if resource_type else None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Resource):
            return NotImplemented
        return (
            self.resource_id == other.resource_id
            and self.resource_type == other.resource_type
        )

    def __hash__(self) -> int:
        return hash((self.resource_id, self.resource_type))
