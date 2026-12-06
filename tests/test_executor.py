
from sentinel.database.connection import (
    get_connection,
    initialize_database
)
from sentinel.recovery.approval import (
    create_approval_request,
    decide_approval
)
from sentinel.recovery.executor import execute_approved_recovery


def main():
    initialize_database()

    # Find an active incident.
    with get_connection() as connection:
        incident = connection.execute(
            """
            SELECT id FROM incidents
            WHERE status = 'OPEN'
            ORDER BY started_at DESC
            LIMIT 1
            """
        ).fetchone()

    if not incident:
        print("No OPEN incident found.")
        print("Start Sentinel and simulate a failure first.")
        return

    incident_id = incident["id"]

    # Create an approval request.
    request = create_approval_request(
        incident_id=incident_id,
        action="restart_container",
        target="sentinel-monitored-app"
    )

    print("\nAPPROVAL REQUEST CREATED")
    print(request)

    # Simulate explicit operator approval for this test.
    decide_approval(
        approval_id=request["approval_id"],
        approved=True,
        decided_by="test_operator",
        reason="Approved for executor integration testing."
    )

    print("\nAPPROVAL GRANTED")
    print("Starting recovery executor...")

    result = execute_approved_recovery(
        request["approval_id"]
    )

    print("\nRECOVERY RESULT")
    print(result)


if __name__ == "__main__":
    main()
