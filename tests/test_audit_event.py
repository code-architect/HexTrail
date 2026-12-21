"""Tests for the AuditEvent domain aggregate."""

from datetime import datetime, timezone

from audit_system.domain.audit_event import AuditEvent
from audit_system.domain.value_objects import (
    Actor,
    ApplicationId,
    EventId,
    Resource,
    TenantId,
)


def _make_event(*, action="created", payload=None, occurred_at=None):
    return AuditEvent(
        event_id=EventId("evt-1"),
        tenant_id=TenantId("t1"),
        application_id=ApplicationId("app-1"),
        actor=Actor("user-1", "Alice", "employee"),
        action=action,
        resource=Resource("res-1", "document"),
        occurred_at=occurred_at or datetime.now(timezone.utc),
        customer_payload=payload or {"k": "v"},
    )


def test_duplicate_with_identical_content_matches():
    dt = datetime.now(timezone.utc)
    first = _make_event(occurred_at=dt)
    second = _make_event(action="created", occurred_at=dt)
    assert first.content_matches(second)


def test_duplicate_with_different_content_does_not_match():
    dt = datetime.now(timezone.utc)
    first = _make_event(action="created", occurred_at=dt)
    second = _make_event(action="deleted", occurred_at=dt)
    assert not first.content_matches(second)


def test_event_is_accepted_by_default():
    event = _make_event()
    assert event.is_accepted()


def test_content_signature_is_stable():
    dt = datetime.now(timezone.utc)
    first = _make_event(occurred_at=dt)
    second = _make_event(occurred_at=dt)
    assert first.content_signature() == second.content_signature()
