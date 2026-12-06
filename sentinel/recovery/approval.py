
import uuid
from datetime import datetime, timedelta, timezone

from sentinel.database.connection import (
    get_connection,
    initialize_database
)

from sentinel.recovery.policies import (
    validate_recovery_action,
    requires_human_approval
)


APPROVAL_EXPIRY_MINUTES = 10


def create_approval_request(
    incident_id: str,
    action: str,
    target: str
) -> dict:
    """
    Create a recovery approval request.

    Safety checks:
    1. Incident ID and target must be provided.
    2. Recovery action must exist in the allowlist.
    3. Action must require human approval.
    4. Incident must exist and remain OPEN.
    """

    if not incident_id or not incident_id.strip():
        raise ValueError("Incident ID is required.")

    if not target or not target.strip():
        raise ValueError("Recovery target is required.")

    # Validate the requested recovery action.
    policy = validate_recovery_action(action)

    if not policy.allowed:
        raise PermissionError(policy.reason)

    if not requires_human_approval(action):
        raise ValueError(
            "This action does not require human approval."
        )

    initialize_database()

    approval_id = str(uuid.uuid4())

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(
        minutes=APPROVAL_EXPIRY_MINUTES
    )

    with get_connection() as connection:

        # Verify that the incident exists and is OPEN.
        incident = connection.execute(
            """
            SELECT id, status
            FROM incidents
            WHERE id = ?
            """,
            (incident_id,)
        ).fetchone()

        if not incident:
            raise ValueError("Incident does not exist.")

        if incident["status"] != "OPEN":
            raise ValueError(
                "Recovery approval can only be requested "
                "for an OPEN incident."
            )

        # Store the approval request.
        connection.execute(
            """
            INSERT INTO recovery_approvals (
                approval_id,
                incident_id,
                action,
                target,
                status,
                requested_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                approval_id,
                incident_id,
                action,
                target,
                "PENDING",
                now.isoformat(),
                expires_at.isoformat()
            )
        )

        connection.commit()

    return {
        "approval_id": approval_id,
        "incident_id": incident_id,
        "action": action,
        "target": target,
        "status": "PENDING",
        "requested_at": now.isoformat(),
        "expires_at": expires_at.isoformat()
    }


def decide_approval(
    approval_id: str,
    approved: bool,
    decided_by: str,
    reason: str = ""
) -> dict:
    """
    Approve or reject a pending recovery request.

    The decision is recorded in SQLite.
    No recovery action is executed here.

    Actual recovery execution is handled separately
    by executor.py.
    """

    if not approval_id or not approval_id.strip():
        raise ValueError("Approval ID is required.")

    if not decided_by or not decided_by.strip():
        raise ValueError("Approver identity is required.")

    if not isinstance(approved, bool):
        raise ValueError("Decision must be True or False.")

    initialize_database()

    now = datetime.now(timezone.utc)

    with get_connection() as connection:

        request = connection.execute(
            """
            SELECT *
            FROM recovery_approvals
            WHERE approval_id = ?
            """,
            (approval_id,)
        ).fetchone()

        if not request:
            raise ValueError(
                "Approval request not found."
            )

        if request["status"] != "PENDING":
            raise ValueError(
                f"Request is already {request['status']}."
            )

        expires_at = datetime.fromisoformat(
            request["expires_at"]
        )

        # Expire requests that exceeded their validity period.
        if now >= expires_at:

            connection.execute(
                """
                UPDATE recovery_approvals
                SET status = 'EXPIRED',
                    decided_at = ?
                WHERE approval_id = ?
                  AND status = 'PENDING'
                """,
                (
                    now.isoformat(),
                    approval_id
                )
            )

            connection.commit()

            raise ValueError(
                "Approval request has expired."
            )

        status = "APPROVED" if approved else "REJECTED"

        # Atomic update prevents multiple decisions
        # from changing the same pending request.
        cursor = connection.execute(
            """
            UPDATE recovery_approvals
            SET status = ?,
                decided_at = ?,
                decided_by = ?,
                decision_reason = ?
            WHERE approval_id = ?
              AND status = 'PENDING'
            """,
            (
                status,
                now.isoformat(),
                decided_by.strip(),
                reason,
                approval_id
            )
        )

        if cursor.rowcount != 1:
            raise ValueError(
                "Approval request has already been processed."
            )

        connection.commit()

    return {
        "approval_id": approval_id,
        "status": status,
        "decided_by": decided_by.strip(),
        "reason": reason,
        "decided_at": now.isoformat()
    }


def get_approval(
    approval_id: str
) -> dict | None:
    """
    Retrieve an approval request using its ID.
    """

    if not approval_id or not approval_id.strip():
        raise ValueError("Approval ID is required.")

    initialize_database()

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT *
            FROM recovery_approvals
            WHERE approval_id = ?
            """,
            (approval_id,)
        ).fetchone()

    return dict(row) if row else None
