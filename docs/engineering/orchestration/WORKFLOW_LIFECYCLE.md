# Workflow Lifecycle

States:

`DRAFT -> VALIDATING -> BLOCKED/READY -> QUEUED -> RUNNING -> COMPLETED/COMPLETED_WITH_ERRORS/FAILED/CANCELLED`

Paused and recovering states are supported. Invalid transitions raise `ValueError`. Completed states are terminal.
