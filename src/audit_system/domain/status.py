"""Status constants for audit event processing.

Acceptance, archive, proof, and processing status are kept separate so that
later processing can proceed independently of event acceptance.
"""

# Acceptance status: whether the event was accepted.
ACCEPTANCE_STATUS_ACCEPTED = "accepted"
ACCEPTANCE_STATUS_REJECTED = "rejected"

# Archive status: whether the event payload has been archived.
ARCHIVE_STATUS_PENDING = "pending"
ARCHIVE_STATUS_ARCHIVED = "archived"
ARCHIVE_STATUS_FAILED = "failed"

# Integrity proof status: whether a proof exists for the event.
PROOF_STATUS_PENDING = "pending"
PROOF_STATUS_PROVEN = "proven"
PROOF_STATUS_FAILED = "failed"
PROOF_STATUS_UNKNOWN = "unknown"

# Processing status: retry/processing state of asynchronous work.
PROCESSING_STATUS_PENDING = "pending"
PROCESSING_STATUS_PROCESSING = "processing"
PROCESSING_STATUS_COMPLETED = "completed"
PROCESSING_STATUS_FAILED = "failed"
