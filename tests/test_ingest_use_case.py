"""Tests for the ingest audit event use case."""

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest

from audit_system.application.use_cases.ingest_audit_event import (
    AcceptanceReceipt,
    IngestAuditEventCommand,
    IngestAuditEventUseCase,
)
from audit_system.domain.audit_event import AuditEvent
from audit_system.domain.exceptions import ConflictingAuditEventError


@dataclass
class FakeUnitOfWork:
    committed: bool = False
    rolled_back: bool = False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


@dataclass
class FakeRepository:
    events: dict = None

    def __post_init__(self):
        if self.events is None:
            self.events = {}

    def add(self, event):
        key = (str(event.tenant_id), str(event.application_id), str(event.event_id))
        if key in self.events:
            raise AssertionError("duplicate add")
        self.events[key] = event

    def get_by_event_key(self, tenant_id, application_id, event_id):
        return self.events.get((tenant_id, application_id, event_id))

    def exists(self, tenant_id, application_id, event_id):
        return (tenant_id, application_id, event_id) in self.events


def _command(**overrides):
    base = dict(
        tenant_id="t1",
        application_id="app-1",
        event_id="evt-1",
        actor_id="user-1",
        actor_name="Alice",
        actor_type="employee",
        action="created",
        resource_id="res-1",
        resource_type="document",
        occurred_at=datetime.now(timezone.utc),
        customer_payload={"k": "v"},
    )
    base.update(overrides)
    return IngestAuditEventCommand(**base)


def test_ingest_new_event_returns_receipt_and_commits():
    repo = FakeRepository()
    uow = FakeUnitOfWork()
    use_case = IngestAuditEventUseCase(repo, uow)

    receipt = use_case.execute(_command())

    assert isinstance(receipt, AcceptanceReceipt)
    assert receipt.is_duplicate is False
    assert receipt.event_id == "evt-1"
    assert uow.committed is True
    assert len(repo.events) == 1


def test_duplicate_returns_prior_receipt_without_duplicate():
    repo = FakeRepository()
    uow = FakeUnitOfWork()
    use_case = IngestAuditEventUseCase(repo, uow)

    dt = datetime.now(timezone.utc)
    use_case.execute(_command(occurred_at=dt))
    receipt = use_case.execute(_command(occurred_at=dt))

    assert receipt.is_duplicate is True
    assert uow.committed is True  # committed once for the first event
    assert len(repo.events) == 1


def test_conflicting_content_raises():
    repo = FakeRepository()
    uow = FakeUnitOfWork()
    use_case = IngestAuditEventUseCase(repo, uow)

    dt = datetime.now(timezone.utc)
    use_case.execute(_command(action="created", occurred_at=dt))

    with pytest.raises(ConflictingAuditEventError):
        use_case.execute(_command(action="deleted", occurred_at=dt))

    assert len(repo.events) == 1
