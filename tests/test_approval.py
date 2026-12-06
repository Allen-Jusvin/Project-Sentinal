
from sentinel.database.connection import get_connection

from sentinel.recovery.approval import (
    create_approval_request,
    decide_approval,
    get_approval
)


def main():
    # Use an existing incident.
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id
            FROM incidents
            ORDER BY started_at DESC
            LIMIT 1
            """
        ).fetchone()

    if not row:
        print("No incidents found. Create an incident first.")
        return

    incident_id = row["id"]

    print("=" * 50)
    print("SENTINEL - HUMAN APPROVAL TEST")
    print("=" * 50)

    # Create approval request.
    request = create_approval_request(
        incident_id=incident_id,
        action="restart_container",
        target="sentinel-monitored-app"
    )

    print("\nAPPROVAL REQUEST")
    print(request)

    # Simulate an operator approving the request.
    decision = decide_approval(
        approval_id=request["approval_id"],
        approved=True,
        decided_by="test_operator",
        reason="Approved for recovery testing."
    )

    print("\nAPPROVAL DECISION")
    print(decision)

    # Verify persisted record.
    saved = get_approval(request["approval_id"])

    print("\nDATABASE RECORD")
    print(saved)


if __name__ == "__main__":
    main()
