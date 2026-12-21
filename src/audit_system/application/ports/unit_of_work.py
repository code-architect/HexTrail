"""Unit of work port for transactional persistence."""

from typing import Protocol


class UnitOfWork(Protocol):
    """Coordinate persistence within a single transaction."""

    def commit(self) -> None:
        """Commit all pending changes durably."""

    def rollback(self) -> None:
        """Roll back pending changes."""
