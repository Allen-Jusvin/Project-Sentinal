
import time
from datetime import datetime, timezone

import docker
from docker.errors import DockerException, NotFound

from sentinel.database.connection import (
    get_connection,
    initialize_database
)
from sentinel.monitoring.health import check_health
from sentinel.recovery.policies import validate_recovery_action


# Trusted configuration: never take the container name from the AI.
AUTHORIZED_CONTAINER = "sentinel-monitored-app"
AUTHORIZED_LABEL = "sentinel.managed"
HEALTH_URL = "http://127.0.0.1:8001"

HEALTH_TIMEOUT_SECONDS = 45
HEALTH_CHECK_INTERVAL = 2
REQUIRED_HEALTHY_CHECKS = 3


def update_approval_status(approval_id: str, status: str):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE recovery_approvals
            SET status = ?
            WHERE approval_id = ?
              AND status = 'EXECUTING'
            """,
            (status, approval_id)
        )
        connection.commit()


def verify_application_health() -> dict:
    deadline = time.monotonic() + HEALTH_TIMEOUT_SECONDS
    consecutive_successes = 0
    last_result = None

    while time.monotonic() < deadline:
        last_result = check_health(HEALTH_URL)

        if last_result.get("healthy") is True:
            consecutive_successes += 1

            if consecutive_successes >= REQUIRED_HEALTHY_CHECKS:
                return {
                    "verified": True,
                    "healthy_checks": consecutive_successes,
                    "last_health": last_result
                }
        else:
            consecutive_successes = 0

        time.sleep(HEALTH_CHECK_INTERVAL)

    return {
        "verified": False,
        "healthy_checks": consecutive_successes,
        "last_health": last_result
    }


def execute_approved_recovery(approval_id: str) -> dict:
    if not approval_id:
        raise ValueError("Approval ID is required.")

    initialize_database()

    now = datetime.now(timezone.utc)

    # Step 1: Validate the approval and reserve it for execution.
    with get_connection() as connection:
        request = connection.execute(
            """
            SELECT * FROM recovery_approvals
            WHERE approval_id = ?
            """,
            (approval_id,)
        ).fetchone()

        if not request:
            raise ValueError("Approval request not found.")

        if request["status"] != "APPROVED":
            raise PermissionError(
                f"Recovery not authorized. Status: {request['status']}"
            )

        expires_at = datetime.fromisoformat(request["expires_at"])

        if now >= expires_at:
            connection.execute("""
                UPDATE recovery_approvals
                SET status = 'EXPIRED'
                WHERE approval_id = ?
                AND status = 'APPROVED'
            """, (approval_id,))

            connection.commit()

            raise PermissionError("Approval request has expired.")

        # Only this exact recovery action is implemented.
        policy = validate_recovery_action(request["action"])

        if not policy.allowed:
            raise PermissionError(policy.reason)

        if request["action"] != "restart_container":
            raise PermissionError("Unsupported recovery action.")

        # Never allow AI or a request to select another container.
        if request["target"] != AUTHORIZED_CONTAINER:
            raise PermissionError("Unauthorized recovery target.")

        incident = connection.execute(
            "SELECT status FROM incidents WHERE id = ?",
            (request["incident_id"],)
        ).fetchone()

        if not incident or incident["status"] != "OPEN":
            raise PermissionError(
                "The incident must still be OPEN before recovery."
            )

        # Atomic status transition prevents duplicate execution.
        cursor = connection.execute(
            """
            UPDATE recovery_approvals
            SET status = 'EXECUTING'
            WHERE approval_id = ?
              AND status = 'APPROVED'
              AND expires_at > ?
            """,
            (approval_id, now.isoformat())
        )

        if cursor.rowcount != 1:
            raise PermissionError(
                "Approval could not be reserved for execution."
            )

        connection.commit()

    # Step 2: Connect to Docker and validate the container.
    try:
        client = docker.from_env()
        client.ping()

        container = client.containers.get(AUTHORIZED_CONTAINER)
        container.reload()

        if container.labels.get(AUTHORIZED_LABEL) != "true":
            raise PermissionError(
                "Container is missing the Sentinel authorization label."
            )

        if container.status != "running":
            raise RuntimeError(
                f"Container is not running: {container.status}"
            )

        # Step 3: Execute the approved restart.
        print("SENTINEL RECOVERY EXECUTOR")
        print(f"Approval ID: {approval_id}")
        print(f"Authorized container: {AUTHORIZED_CONTAINER}")
        print("Executing approved container restart...")

        container.restart(timeout=10)

        # Step 4: Verify actual application health.
        print("Container restarted. Verifying application health...")

        verification = verify_application_health()

        if not verification["verified"]:
            raise RuntimeError(
                "Container restarted, but application health "
                "could not be verified."
            )

        update_approval_status(approval_id, "EXECUTED")

        return {
            "success": True,
            "approval_id": approval_id,
            "incident_id": request["incident_id"],
            "action": "restart_container",
            "target": AUTHORIZED_CONTAINER,
            "status": "EXECUTED",
            "verification": verification
        }

    except Exception as error:
        update_approval_status(approval_id, "FAILED")

        return {
            "success": False,
            "approval_id": approval_id,
            "status": "FAILED",
            "error": str(error)
        }
