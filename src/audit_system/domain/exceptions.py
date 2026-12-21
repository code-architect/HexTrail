"""Domain exceptions for the audit system."""


class AuditDomainError(Exception):
    """Base exception for all domain errors."""


class InvalidAuditEventError(AuditDomainError):
    """Raised when an audit event fails validation."""


class ConflictingAuditEventError(AuditDomainError):
    """Raised when the same event key is submitted with different content."""
