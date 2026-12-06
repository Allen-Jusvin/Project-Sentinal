
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from sentinel.database.connection import (
    get_connection,
    initialize_database
)

from sentinel.intelligence.investigation_history import (
    get_investigation_history,
    get_latest_investigation
)

from sentinel.recovery.approval import (
    create_approval_request,
    decide_approval,
    get_approval
)

from sentinel.recovery.executor import (
    execute_approved_recovery,
    AUTHORIZED_CONTAINER
)


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="Project Sentinel API",
    description=(
        "Incident monitoring, AI investigation, "
        "and controlled recovery management API"
    ),
    version="1.0.0"
)


# ============================================================
# REQUEST MODELS
# ============================================================

class RecoveryApprovalRequest(BaseModel):
    action: str = Field(
        default="restart_container",
        min_length=1,
        max_length=100
    )


class RecoveryDecisionRequest(BaseModel):
    approved: bool
    decided_by: str = Field(
        min_length=1,
        max_length=100
    )
    reason: str = Field(
        default="",
        max_length=1000
    )


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
def root():
    return {
        "name": "Project Sentinel API",
        "version": "1.0.0",
        "status": "running"
    }


# ============================================================
# INCIDENT LIST API
# GET /api/incidents
# ============================================================

@app.get("/api/incidents")
def get_incidents(
    status: str | None = None,
    severity: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0)
):

    initialize_database()

    conditions = []
    parameters = []

    if status:
        conditions.append("UPPER(status) = ?")
        parameters.append(status.strip().upper())

    if severity:
        conditions.append("UPPER(severity) = ?")
        parameters.append(severity.strip().upper())

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    with get_connection() as connection:

        count_query = f"""
            SELECT COUNT(*)
            FROM incidents
            {where_clause}
        """

        total = connection.execute(
            count_query,
            parameters
        ).fetchone()[0]

        incidents_query = f"""
            SELECT
                id,
                type,
                severity,
                status,
                started_at,
                last_seen_at,
                resolved_at,
                occurrences
            FROM incidents
            {where_clause}
            ORDER BY started_at DESC
            LIMIT ? OFFSET ?
        """

        rows = connection.execute(
            incidents_query,
            parameters + [limit, offset]
        ).fetchall()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "returned": len(rows),
        "incidents": [
            dict(row) for row in rows
        ]
    }


# ============================================================
# INCIDENT DETAILS API
# GET /api/incidents/{incident_id}
# ============================================================

@app.get("/api/incidents/{incident_id}")
def get_incident_details(incident_id: str):

    initialize_database()

    with get_connection() as connection:

        incident = connection.execute(
            """
            SELECT
                id,
                type,
                severity,
                status,
                started_at,
                last_seen_at,
                resolved_at,
                occurrences,
                evidence
            FROM incidents
            WHERE id = ?
            """,
            (incident_id,)
        ).fetchone()

        if incident is None:
            raise HTTPException(
                status_code=404,
                detail="Incident not found."
            )

        event_rows = connection.execute(
            """
            SELECT
                event_id,
                event_type,
                event_time,
                details
            FROM incident_events
            WHERE incident_id = ?
            ORDER BY event_time ASC, event_id ASC
            """,
            (incident_id,)
        ).fetchall()

        approval_rows = connection.execute(
            """
            SELECT
                approval_id,
                action,
                target,
                status,
                requested_at,
                expires_at,
                decided_at,
                decided_by,
                decision_reason
            FROM recovery_approvals
            WHERE incident_id = ?
            ORDER BY requested_at DESC
            """,
            (incident_id,)
        ).fetchall()

    investigation_history = get_investigation_history(
        incident_id
    )

    latest_investigation = get_latest_investigation(
        incident_id
    )

    events = [
        dict(row) for row in event_rows
    ]

    approvals = [
        dict(row) for row in approval_rows
    ]

    return {
        "incident": dict(incident),

        "investigation_summary": {
            "total_investigations": len(
                investigation_history
            ),
            "latest_stage": (
                latest_investigation["stage"]
                if latest_investigation else None
            ),
            "latest_investigated_at": (
                latest_investigation["investigated_at"]
                if latest_investigation else None
            )
        },

        "latest_investigation": latest_investigation,

        "investigation_history": investigation_history,

        "recovery": {
            "total_approval_requests": len(approvals),
            "approvals": approvals
        },

        "event_history": {
            "total_events": len(events),
            "events": events
        }
    }


# ============================================================
# INVESTIGATION HISTORY API
# GET /api/incidents/{incident_id}/investigations
# ============================================================

@app.get("/api/incidents/{incident_id}/investigations")
def get_incident_investigations(incident_id: str):

    initialize_database()

    with get_connection() as connection:

        incident = connection.execute(
            """
            SELECT
                id,
                type,
                severity,
                status,
                started_at,
                last_seen_at,
                resolved_at,
                occurrences
            FROM incidents
            WHERE id = ?
            """,
            (incident_id,)
        ).fetchone()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    history = get_investigation_history(
        incident_id
    )

    return {
        "incident": dict(incident),
        "investigation_count": len(history),
        "investigations": history
    }


# ============================================================
# CREATE RECOVERY APPROVAL REQUEST
# POST /api/incidents/{incident_id}/recovery-approvals
# ============================================================

@app.post("/api/incidents/{incident_id}/recovery-approvals")
def create_recovery_approval(
    incident_id: str,
    request: RecoveryApprovalRequest
):

    try:

        approval = create_approval_request(
            incident_id=incident_id,
            action=request.action,
            target=AUTHORIZED_CONTAINER
        )

        return {
            "success": True,
            "message": "Recovery approval request created.",
            "approval": approval
        }

    except ValueError as error:

        message = str(error)

        if message == "Incident does not exist.":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )

    except PermissionError as error:

        raise HTTPException(
            status_code=403,
            detail=str(error)
        )


# ============================================================
# GET RECOVERY APPROVAL DETAILS
# GET /api/recovery-approvals/{approval_id}
# ============================================================

@app.get("/api/recovery-approvals/{approval_id}")
def get_recovery_approval(approval_id: str):

    approval = get_approval(approval_id)

    if approval is None:
        raise HTTPException(
            status_code=404,
            detail="Recovery approval request not found."
        )

    return {
        "success": True,
        "approval": approval
    }


# ============================================================
# APPROVE OR REJECT RECOVERY
# POST /api/recovery-approvals/{approval_id}/decision
# ============================================================

@app.post("/api/recovery-approvals/{approval_id}/decision")
def make_recovery_decision(
    approval_id: str,
    request: RecoveryDecisionRequest
):

    try:

        result = decide_approval(
            approval_id=approval_id,
            approved=request.approved,
            decided_by=request.decided_by,
            reason=request.reason
        )

        return {
            "success": True,
            "message": (
                "Recovery request approved."
                if request.approved
                else "Recovery request rejected."
            ),
            "decision": result
        }

    except ValueError as error:

        message = str(error)

        if message == "Approval request not found.":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        if message == "Approval request has expired.":
            raise HTTPException(
                status_code=410,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )

    except PermissionError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# ============================================================
# EXECUTE APPROVED RECOVERY
# POST /api/recovery-approvals/{approval_id}/execute
# ============================================================

@app.post("/api/recovery-approvals/{approval_id}/execute")
def execute_recovery(approval_id: str):

    try:

        result = execute_approved_recovery(
            approval_id
        )

        if not result.get("success"):

            return {
                "success": False,
                "message": "Recovery execution failed.",
                "result": result
            }

        return {
            "success": True,
            "message": "Recovery executed and verified.",
            "result": result
        }

    except ValueError as error:

        message = str(error)

        if message == "Approval request not found.":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )

    except PermissionError as error:

        raise HTTPException(
            status_code=403,
            detail=str(error)
        )
