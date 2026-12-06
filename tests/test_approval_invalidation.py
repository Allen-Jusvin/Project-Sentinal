
import uuid
from datetime import datetime, timedelta, timezone

from sentinel.database.connection import (
    get_connection,
    initialize_database
)

from sentinel.incidents.manager import IncidentManager

from sentinel.recovery.approval import (
    create_approval_request,
    decide_approval
)


def run_test():
    initialize_database()

    incident_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    print("=" * 60)
    print("SENTINEL - APPROVAL INVALIDATION TEST")
    print("=" * 60)

    # 1. Create a temporary OPEN incident.
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO incidents (
                id, type, severity, status,
                started_at, last_seen_at,
                resolved_at, occurrences, evidence
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            incident_id,
            "TEST_APPROVAL_INVALIDATION",
            "HIGH",
            "OPEN",
            now,
            now,
            None,
            1,
            "{}"
        ))
        connection.commit()

    print("\n[1] Temporary incident created:", incident_id)

    try:
        # 2. Create a recovery approval.
        approval = create_approval_request(
            incident_id=incident_id,
            action="restart_container",
            target="sentinel-monitored-app"
        )

        approval_id = approval["approval_id"]

        print("[2] Approval created:", approval_id)
        print("    Status:", approval["status"])

        # 3. Approve it.
        decision = decide_approval(
            approval_id=approval_id,
            approved=True,
            decided_by="sentinel-test",
            reason="Testing automatic invalidation."
        )

        print("[3] Human decision:", decision["status"])

        # 4. Initialize manager and load the OPEN incident.
        manager = IncidentManager()

        assert "TEST_APPROVAL_INVALIDATION" in manager.active_incidents

        # 5. Simulate recovery: no incidents detected.
        events = manager.process({
            "incidents": []
        })

        print("\n[4] Incident manager events:")

        for event in events:
            print("   ", event["event"])

        # 6. Verify incident and approval states.
        with get_connection() as connection:
            incident = connection.execute("""
                SELECT status
                FROM incidents
                WHERE id = ?
            """, (incident_id,)).fetchone()

            approval_row = connection.execute("""
                SELECT status
                FROM recovery_approvals
                WHERE approval_id = ?
            """, (approval_id,)).fetchone()

            event_rows = connection.execute("""
                SELECT event_type
                FROM incident_events
                WHERE incident_id = ?
                ORDER BY event_id
            """, (incident_id,)).fetchall()

        incident_status = incident["status"]
        approval_status = approval_row["status"]

        event_types = [
            row["event_type"]
            for row in event_rows
        ]

        print("\n[5] FINAL VERIFICATION")
        print("-" * 60)
        print("Incident status:", incident_status)
        print("Approval status:", approval_status)
        print("Recorded events:", event_types)

        assert incident_status == "RESOLVED"
        assert approval_status == "INVALIDATED"
        assert "INCIDENT_RESOLVED" in event_types
        assert "RECOVERY_APPROVALS_INVALIDATED" in event_types

        print("\nSUCCESS: Automatic approval invalidation works!")

    finally:
        # 7. Remove only this test's records.
        with get_connection() as connection:
            connection.execute(
                "DELETE FROM incident_events WHERE incident_id = ?",
                (incident_id,)
            )
            connection.execute(
                "DELETE FROM recovery_approvals WHERE incident_id = ?",
                (incident_id,)
            )
            connection.execute(
                "DELETE FROM incidents WHERE id = ?",
                (incident_id,)
            )
            connection.commit()

        print("\nTemporary test records cleaned up.")


if __name__ == "__main__":
    run_test()
